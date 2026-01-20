/**
 * Frontend Web Mining Integration Test
 * Tests the webMiningService against the running backend
 */

// Test script to validate frontend-backend integration
async function testWebMiningIntegration() {
  const baseURL = 'http://localhost:8000/api/v1';
  
  console.log('🔍 Testing Frontend Web Mining Integration...');
  
  try {
    // Test 1: Authentication
    console.log('\n1. Testing Authentication...');
    const authResponse = await fetch(`${baseURL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: 'admin', password: 'admin123' })
    });
    
    if (!authResponse.ok) {
      throw new Error('Authentication failed');
    }
    
    const authData = await authResponse.json();
    const token = authData.access_token;
    console.log('✅ Authentication successful');
    
    const authHeaders = {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    };
    
    // Test 2: Web Mining Statistics
    console.log('\n2. Testing Web Mining Statistics...');
    const statsResponse = await fetch(`${baseURL}/web-mining/statistics`, {
      headers: authHeaders
    });
    
    if (!statsResponse.ok) {
      throw new Error('Statistics request failed');
    }
    
    const statsData = await statsResponse.json();
    console.log('✅ Statistics retrieved:', statsData);
    
    // Test 3: Sources Status
    console.log('\n3. Testing Sources Status...');
    const sourcesResponse = await fetch(`${baseURL}/web-mining/sources/status`, {
      headers: authHeaders
    });
    
    if (!sourcesResponse.ok) {
      throw new Error('Sources status request failed');
    }
    
    const sourcesData = await sourcesResponse.json();
    console.log('✅ Sources status retrieved:', Object.keys(sourcesData.sources || {}));
    
    // Test 4: Alumni Search Initiation
    console.log('\n4. Testing Alumni Search Initiation...');
    const alumniId = 'WM2025001';
    const searchResponse = await fetch(`${baseURL}/web-mining/search/alumni/${alumniId}`, {
      method: 'POST',
      headers: authHeaders
    });
    
    if (!searchResponse.ok) {
      throw new Error('Alumni search initiation failed');
    }
    
    const searchData = await searchResponse.json();
    console.log('✅ Alumni search initiated:', searchData);
    
    console.log('\n🎉 Frontend Web Mining Integration: ALL TESTS PASSED!');
    console.log('✅ Authentication working');
    console.log('✅ Statistics API working');
    console.log('✅ Sources status API working'); 
    console.log('✅ Alumni search API working');
    
    return {
      success: true,
      statistics: statsData,
      sources: sourcesData,
      searchResult: searchData
    };
    
  } catch (error) {
    console.error('❌ Integration test failed:', error);
    return {
      success: false,
      error: error.message
    };
  }
}

// Export for use in browser console
window.testWebMiningIntegration = testWebMiningIntegration;

console.log('💡 Run testWebMiningIntegration() in the browser console to test the integration');