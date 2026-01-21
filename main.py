"""
MDM Main Entry Point
Master Data Management System for Bavarian Diocese
"""

import logging
import sys
import argparse
from pathlib import Path
from src.orchestrator.mdm_orchestrator import MDMOrchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/mdm_integration.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='MDM Integration System')
    parser.add_argument('--config', type=str, default='src/config/config.json',
                       help='Path to configuration file')
    parser.add_argument('--system', type=str, help='Sync specific system only')
    parser.add_argument('--entity', type=str, nargs='+', help='Sync specific entity types')
    parser.add_argument('--all', action='store_true', help='Sync all systems')
    parser.add_argument('--parallel', action='store_true', help='Sync systems in parallel')
    parser.add_argument('--status', type=str, nargs='?', const='all',
                       help='Show sync status (optionally for specific system)')
    parser.add_argument('--schedule', action='store_true', help='Run scheduler')
    
    args = parser.parse_args()
    
    # Create logs directory if it doesn't exist
    Path('logs').mkdir(exist_ok=True)
    
    try:
        orchestrator = MDMOrchestrator(args.config)
        
        # Test database connection
        if not orchestrator.db.test_connection():
            logger.error("Database connection test failed")
            sys.exit(1)
        
        logger.info("MDM Orchestrator initialized successfully")
        
        # Handle different commands
        if args.status:
            if args.status == 'all':
                status = orchestrator.get_sync_status()
            else:
                status = orchestrator.get_sync_status(args.status)
            
            print("\n=== Sync Status ===")
            for record in status.get('records', []):
                print(f"{record['System_Name']} - {record['Entity_Type']}: "
                      f"{record['Status']} ({record['Records_Successful']}/{record['Records_Processed']})")
        
        elif args.schedule:
            logger.info("Starting MDM scheduler...")
            orchestrator.run_scheduler()
        
        elif args.all:
            if args.parallel:
                logger.info("Syncing all systems in parallel...")
                results = orchestrator.sync_all_parallel(args.entity)
            else:
                logger.info("Syncing all systems sequentially...")
                results = orchestrator.sync_all_systems(args.entity)
            
            print("\n=== Sync Results ===")
            for system, result in results.items():
                print(f"\n{system}: {result.get('status', 'Unknown')}")
                if 'results' in result:
                    for entity, entity_result in result['results'].items():
                        print(f"  {entity}: {entity_result.get('status', 'Unknown')}")
        
        elif args.system:
            logger.info(f"Syncing system: {args.system}")
            result = orchestrator.sync_system(args.system, args.entity)
            print(f"\n=== Sync Result for {args.system} ===")
            print(f"Status: {result.get('status', 'Unknown')}")
            if 'results' in result:
                for entity, entity_result in result['results'].items():
                    print(f"{entity}: {entity_result.get('status', 'Unknown')}")
        
        else:
            parser.print_help()
    
    except Exception as e:
        logger.error(f"Error in main: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
