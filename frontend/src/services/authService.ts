import { ApiService } from './apiClient';

// Authentication interfaces
export interface LoginRequest {
  username: string;  // Changed from email to match backend
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user?: User;  // Made optional since backend doesn't return user in login response
}

export interface User {
  id: number;  // Changed from user_id: string to match backend
  email: string;
  username: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// Real authentication service connecting to FastAPI backend
class AuthService extends ApiService {
  // Login using shared axios client (baseURL should already include /api/v1)
  async login(credentials: LoginRequest): Promise<LoginResponse> {
    try {
      const tokenData = await this.post<LoginResponse>('/auth/login', credentials);
      // Store token
      localStorage.setItem('access_token', tokenData.access_token);
      // Fetch user profile
      const user = await this.getCurrentUser();
      return { ...tokenData, user };
    } catch (error: any) {
      throw new Error(error?.response?.data?.detail || error.message || 'Login failed');
    }
  }

  async getCurrentUser(): Promise<User> {
    try {
      return await this.get<User>('/auth/me');
    } catch (error: any) {
      if (error?.response?.status === 401) {
        localStorage.removeItem('access_token');
      }
      throw new Error(error?.response?.data?.detail || 'Failed to get user information');
    }
  }

  // Refresh token (placeholder - implement if backend supports it)
  async refreshToken(): Promise<LoginResponse> {
    throw new Error('Token refresh not implemented yet');
  }

  // Logout - clear local storage
  async logout(): Promise<void> {
    localStorage.removeItem('access_token');
  }

  // Check if user is authenticated
  isAuthenticated(): boolean {
    return !!localStorage.getItem('access_token');
  }
}

export const authService = new AuthService();