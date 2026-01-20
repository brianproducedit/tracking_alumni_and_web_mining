import React, { useState } from 'react';
import axios from 'axios';

const QuickUserTest: React.FC = () => {
  const [status, setStatus] = useState<string>('');

  const testCreateUser = async () => {
    try {
      setStatus('Testing...');
      
      // Get token
      const loginResponse = await axios.post('http://127.0.0.1:8000/api/v1/auth/login', {
        username: 'admin',
        password: 'admin123'
      });
      
      const token = loginResponse.data.access_token;
      console.log('Token obtained:', token.substring(0, 20) + '...');
      
      // Test user creation
      const userData = {
        username: 'testuser' + Math.random().toString(36).substring(7),
        email: 'test' + Math.random().toString(36).substring(7) + '@test.com',
        full_name: 'Test User',
        password: 'password123',
        role: 'staff',
        is_active: true
      };
      
      console.log('Creating user with data:', userData);
      
      const createResponse = await axios.post('http://127.0.0.1:8000/api/v1/users/', userData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      console.log('User created successfully:', createResponse.data);
      setStatus(`Success! User created: ${createResponse.data.username}`);
      
    } catch (error: any) {
      console.error('Error:', error);
      console.error('Error response:', error.response?.data);
      setStatus(`Error: ${error.response?.data?.detail || error.message}`);
    }
  };

  return (
    <div style={{ padding: '20px', border: '2px solid red', margin: '20px' }}>
      <h3>Quick User Creation Test</h3>
      <button onClick={testCreateUser}>Test Create User</button>
      <div style={{ marginTop: '10px', fontWeight: 'bold' }}>
        Status: {status}
      </div>
    </div>
  );
};

export default QuickUserTest;