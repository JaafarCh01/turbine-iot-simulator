#!/usr/bin/env python3
"""
Turbine IoT Data Simulator
Generates realistic sensor data and sends it to the Laravel API
"""

import asyncio
import logging
import signal
import sys
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any
import json
import argparse
from pathlib import Path

# Rich console for beautiful output
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.live import Live
from rich.layout import Layout
from rich.text import Text
import schedule

# Local imports
from config.settings import (
    api_config, simulator_config, operating_ranges, failure_scenarios,
    TURBINE_LOCATIONS, DAILY_PATTERNS, SEASONAL_PATTERNS, get_config_summary
)
from utils.turbine_client import TurbineClient, TurbineInfo, print_turbine_summary
from simulators.sensor_generator import SensorDataGenerator

# Setup logging
logging.basicConfig(
    level=getattr(logging, simulator_config.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/simulator.log') if simulator_config.log_to_file else logging.NullHandler()
    ]
)

logger = logging.getLogger(__name__)
console = Console()

class TurbineSimulator:
    """Main simulator class that orchestrates the IoT data generation"""
    
    def __init__(self):
        self.client = TurbineClient(api_config.base_url, api_config.timeout)
        self.generator = SensorDataGenerator({
            'operating_ranges': operating_ranges.__dict__,
            'failure_scenarios': failure_scenarios.__dict__,
            'enable_failure_scenarios': simulator_config.enable_failure_scenarios,
            'failure_probability': simulator_config.failure_probability,
            'add_noise': simulator_config.add_noise,
            'noise_level': simulator_config.noise_level,
            'weather_variation': simulator_config.weather_variation,
            'seasonal_patterns': simulator_config.seasonal_patterns,
            'turbine_locations': TURBINE_LOCATIONS,
            'daily_patterns': DAILY_PATTERNS,
            'seasonal_patterns_data': SEASONAL_PATTERNS
        })
        
        self.turbines: List[TurbineInfo] = []
        self.active_turbines: List[TurbineInfo] = []
        self.running = False
        self.stats = {
            'readings_sent': 0,
            'successful_readings': 0,
            'failed_readings': 0,
            'predictions_generated': 0,
            'failures_triggered': 0,
            'start_time': None
        }
        
        # Setup graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        console.print("\n🛑 [yellow]Shutdown signal received. Stopping simulator...[/yellow]")
        self.running = False
    
    async def initialize(self) -> bool:
        """Initialize the simulator"""
        console.print(Panel.fit("🌪️  [bold blue]Turbine IoT Simulator[/bold blue] 🌪️", style="blue"))
        
        # Test API connection
        console.print("🔗 Testing Laravel API connection...")
        if not self.client.test_connection():
            console.print("❌ [red]Cannot connect to Laravel API. Please ensure it's running.[/red]")
            return False
        
        # Fetch turbines
        console.print("📡 Fetching turbine data...")
        self.turbines = self.client.get_all_turbines()
        
        if not self.turbines:
            console.print("❌ [red]No turbines found![/red]")
            return False
        
        # Filter active turbines
        self.active_turbines = [t for t in self.turbines if t.status == 'ACTIVE']
        
        if not self.active_turbines:
            console.print("⚠️  [yellow]No active turbines found. Using all turbines.[/yellow]")
            self.active_turbines = self.turbines
        
        # Register turbines with generator
        for turbine in self.active_turbines:
            self.generator.register_turbine(turbine.id, turbine.name, turbine.location)
        
        # Display summary
        print_turbine_summary(self.turbines)
        console.print(f"✅ [green]Initialized with {len(self.active_turbines)} active turbines[/green]")
        
        return True
    
    def display_config(self) -> None:
        """Display current configuration"""
        config = get_config_summary()
        
        table = Table(title="📋 Simulator Configuration")
        table.add_column("Setting", style="cyan")
        table.add_column("Value", style="magenta")
        
        table.add_row("API Base URL", config['api']['base_url'])
        table.add_row("Data Interval", f"{config['simulator']['data_interval']} seconds")
        table.add_row("Batch Size", str(config['simulator']['batch_size']))
        table.add_row("Active Turbines", str(len(self.active_turbines)))
        table.add_row("Failure Scenarios", "✅ Enabled" if config['simulator']['failure_scenarios'] else "❌ Disabled")
        table.add_row("Weather Variation", "✅ Enabled" if config['simulator']['weather_variation'] else "❌ Disabled")
        table.add_row("Failure Probability", f"{config['failure_probability']*100:.1f}% per hour")
        
        console.print(table)
    
    def display_stats(self) -> Table:
        """Create stats table for live display"""
        table = Table(title="📊 Simulator Statistics")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")
        
        if self.stats['start_time']:
            runtime = datetime.now() - self.stats['start_time']
            table.add_row("Runtime", str(runtime).split('.')[0])
        
        table.add_row("Readings Sent", str(self.stats['readings_sent']))
        table.add_row("Successful", str(self.stats['successful_readings']))
        table.add_row("Failed", str(self.stats['failed_readings']))
        table.add_row("Success Rate", f"{(self.stats['successful_readings']/max(1,self.stats['readings_sent']))*100:.1f}%")
        table.add_row("Predictions Generated", str(self.stats['predictions_generated']))
        table.add_row("Active Failures", str(len([s for s in self.generator.get_all_turbine_statuses() if s['failure_mode'] != 'none'])))
        
        return table
    
    def display_turbine_status(self) -> Table:
        """Create turbine status table"""
        table = Table(title="🌪️  Turbine Status")
        table.add_column("Name", style="cyan", max_width=20)
        table.add_column("Location", style="blue", max_width=15)
        table.add_column("Failure Mode", style="red")
        table.add_column("Progress", style="yellow")
        
        statuses = self.generator.get_all_turbine_statuses()
        for status in statuses[:10]:  # Show first 10
            failure_mode = status['failure_mode']
            if failure_mode == 'none':
                failure_display = "✅ Normal"
                progress_display = "-"
            else:
                failure_display = f"🚨 {failure_mode.replace('_', ' ').title()}"
                progress_display = f"{status['failure_progress']*100:.0f}%"
            
            table.add_row(
                status['name'][:18] + "..." if len(status['name']) > 18 else status['name'],
                status['location_type'].title(),
                failure_display,
                progress_display
            )
        
        if len(statuses) > 10:
            table.add_row("...", "...", f"... and {len(statuses)-10} more", "...")
        
        return table
    
    async def send_sensor_data(self) -> None:
        """Send sensor data for all active turbines"""
        timestamp = datetime.now()
        
        # Generate readings for all turbines
        readings = []
        for turbine in self.active_turbines:
            try:
                reading = self.generator.generate_reading(turbine.id, timestamp)
                reading_dict = reading.to_dict()
                reading_dict['turbine_id'] = turbine.id
                readings.append(reading_dict)
            except Exception as e:
                logger.error(f"Failed to generate reading for {turbine.name}: {e}")
                self.stats['failed_readings'] += 1
        
        if not readings:
            logger.warning("No readings generated")
            return
        
        # Send in batches
        batch_size = simulator_config.batch_size
        for i in range(0, len(readings), batch_size):
            batch = readings[i:i + batch_size]
            
            try:
                result = self.client.send_batch_sensor_data(batch)
                
                self.stats['readings_sent'] += len(batch)
                self.stats['successful_readings'] += result.get('successful', 0)
                self.stats['failed_readings'] += result.get('errors', 0)
                
                # Count predictions generated
                predictions = result.get('predictions', {})
                if isinstance(predictions, dict):
                    self.stats['predictions_generated'] += predictions.get('generated', 0)
                
                logger.info(f"Sent batch of {len(batch)} readings - {result.get('successful', 0)} successful")
                
            except Exception as e:
                logger.error(f"Failed to send batch: {e}")
                self.stats['failed_readings'] += len(batch)
            
            # Small delay between batches
            if i + batch_size < len(readings):
                await asyncio.sleep(0.5)
    
    async def run_simulation(self) -> None:
        """Run the main simulation loop"""
        console.print("\n🚀 [green]Starting simulation...[/green]")
        self.running = True
        self.stats['start_time'] = datetime.now()
        
        # Create layout for live display
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="body")
        )
        layout["body"].split_row(
            Layout(name="left"),
            Layout(name="right")
        )
        
        with Live(layout, refresh_per_second=1, screen=True) as live:
            while self.running:
                try:
                    # Update display
                    layout["header"].update(Panel("🌪️  [bold green]Turbine IoT Simulator - RUNNING[/bold green] 🌪️"))
                    layout["left"].update(self.display_stats())
                    layout["right"].update(self.display_turbine_status())
                    
                    # Send sensor data
                    await self.send_sensor_data()
                    
                    # Wait for next interval
                    await asyncio.sleep(simulator_config.data_interval_seconds)
                    
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    logger.error(f"Error in simulation loop: {e}")
                    await asyncio.sleep(5)  # Wait before retrying
        
        console.print("\n✅ [green]Simulation stopped gracefully[/green]")
    
    async def run_single_batch(self) -> None:
        """Run a single batch of readings (for testing)"""
        console.print("🧪 [yellow]Running single batch test...[/yellow]")
        
        await self.send_sensor_data()
        
        # Display results
        console.print("\n📊 Test Results:")
        stats_table = self.display_stats()
        console.print(stats_table)
        
        # Show turbine statuses
        status_table = self.display_turbine_status()
        console.print(status_table)

async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Turbine IoT Data Simulator')
    parser.add_argument('--test', action='store_true', help='Run a single test batch')
    parser.add_argument('--config', action='store_true', help='Show configuration and exit')
    parser.add_argument('--turbines', action='store_true', help='List turbines and exit')
    args = parser.parse_args()
    
    # Create logs directory
    Path('logs').mkdir(exist_ok=True)
    
    simulator = TurbineSimulator()
    
    # Initialize
    if not await simulator.initialize():
        sys.exit(1)
    
    if args.config:
        simulator.display_config()
        return
    
    if args.turbines:
        print_turbine_summary(simulator.turbines)
        return
    
    if args.test:
        await simulator.run_single_batch()
    else:
        simulator.display_config()
        console.print("\nPress Ctrl+C to stop the simulation")
        await asyncio.sleep(2)  # Give user time to read
        await simulator.run_simulation()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n👋 [yellow]Goodbye![/yellow]")
    except Exception as e:
        console.print(f"\n❌ [red]Fatal error: {e}[/red]")
        sys.exit(1)
