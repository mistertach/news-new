export interface User {
  email: string;
  name: string;
  isAdmin: boolean;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface AuthResponse {
  message: string;
  user: User;
  needs_password?: boolean;
}

class AuthService {
  private baseUrl = '/api/auth';

  async login(credentials: LoginCredentials): Promise<AuthResponse> {
    console.log('AuthService login called with credentials:', credentials);
    const response = await fetch(`${this.baseUrl}/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(credentials),
    });

    console.log('AuthService login response status:', response.status);
    if (!response.ok) {
      const error = await response.json();
      console.log('AuthService login error response:', error);
      throw new Error(error.error || 'Login failed');
    }

    const data = await response.json();
    console.log('AuthService login successful response:', data);
    return data;
  }

  async logout(): Promise<void> {
    const response = await fetch(`${this.baseUrl}/logout`, {
      method: 'POST',
      credentials: 'include',
      cache: 'no-store', // Prevent caching of the logout request
      headers: {
        'Cache-Control': 'no-cache, no-store, must-revalidate',
        'Pragma': 'no-cache',
        'Expires': '0'
      }
    });

    if (!response.ok) {
      throw new Error('Logout failed');
    }
    
    // Clear any cached data
    if (window.caches) {
      try {
        // Attempt to clear fetch cache
        caches.keys().then(names => {
          names.forEach(name => {
            caches.delete(name);
          });
        });
      } catch (e) {
        console.error('Error clearing caches:', e);
      }
    }
  }

  async getCurrentUser(): Promise<User | null> {
    try {
      const response = await fetch(`${this.baseUrl}/me`, {
        credentials: 'include',
      });

      if (!response.ok) {
        if (response.status === 401) {
          return null;
        }
        throw new Error('Failed to get current user');
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error('Error getting current user:', error);
      return null;
    }
  }

  async checkAuth(): Promise<boolean> {
    const user = await this.getCurrentUser();
    return user !== null;
  }

  async checkEmail(email: string): Promise<{ exists: boolean; needs_password?: boolean; user?: User }> {
    console.log('AuthService checkEmail called with:', email);
    try {
      const response = await fetch(`${this.baseUrl}/check-email`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email }),
      });

      console.log('AuthService checkEmail response status:', response.status);
      if (!response.ok) {
        const error = await response.json();
        console.log('AuthService checkEmail error response:', error);
        throw new Error(error.error || 'Email check failed');
      }

      const data = await response.json();
      console.log('AuthService checkEmail successful response:', data);
      return data;
    } catch (error) {
      console.error('Error checking email:', error);
      throw error;
    }
  }
}

export const authService = new AuthService();
