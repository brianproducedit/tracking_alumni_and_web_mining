"""
Quick Web Mining Test - Bypass Privacy Check
Test the core web mining functionality directly
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.core.database import SessionLocal
from app.models.models import Alumni
from app.services.web_mining_service import WebMiningService
import asyncio

def test_web_mining():
    # Get database session
    db = SessionLocal()
    
    try:
        # Get test alumni by reg_number (which is mapped to alumni_id)
        alumni = db.query(Alumni).filter(Alumni.reg_number == "WM2025001").first()
        
        if not alumni:
            print("❌ Test alumni not found")
            return
        
        print(f"🔍 Testing web mining for: {alumni.first_name} {alumni.last_name}")
        print(f"Alumni ID: {alumni.alumni_id}")
        print(f"Faculty: {alumni.faculty}")
        print(f"Department: {alumni.department}")
        
        # Create web mining service
        mining_service = WebMiningService(db)
        
        # Test the comprehensive search
        print("\n🚀 Starting comprehensive alumni search...")
        
        # Run the async function
        results = asyncio.run(mining_service.comprehensive_alumni_search(alumni))
        
        print("\n📊 Mining Results:")
        print(f"Alumni ID: {results['alumni_id']}")
        print(f"Search timestamp: {results['search_timestamp']}")
        print(f"Sources searched: {results['sources_searched']}")
        
        print("\n📈 Data found:")
        for source, data in results['data_found'].items():
            print(f"  {source}: ", end="")
            if isinstance(data, dict) and 'error' in data:
                print(f"❌ {data['error']}")
            else:
                print(f"✅ Data collected ({len(str(data))} chars)")
        
        print("\n✅ Web mining test completed successfully!")
        
    except Exception as e:
        print(f"❌ Web mining test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
    finally:
        db.close()

if __name__ == "__main__":
    test_web_mining()