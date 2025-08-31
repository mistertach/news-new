import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { User, authService } from '../services/auth';

interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => Promise<boolean>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

interface AuthProviderProps {
  children: ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async (): Promise<boolean> => {
    console.log('checkAuth called');
    try {
      const currentUser = await authService.getCurrentUser();
      console.log('Current user from API:', currentUser);
      setUser(currentUser);
      return currentUser !== null;
    } catch (error) {
      console.error('Auth check failed:', error);
      setUser(null);
      return false;
    } finally {
      setLoading(false);
    }
  };

  const login = async (email: string, password: string) => {
    console.log('AuthContext login called with email:', email);
    try {
      await authService.login({ email, password });
      const currentUser = await authService.getCurrentUser();
      console.log('AuthContext login successful, user:', currentUser);
      setUser(currentUser);
    } catch (error) {
      console.log('AuthContext login failed:', error);
      setUser(null);
      throw error;
    }
  };

  const logout = async () => {
    console.log('Logout initiated');
    try {
      await authService.logout();
      console.log('Logout API call successful');
      // Clear all state
      setUser(null);
      setLoading(false); // Set loading to false immediately
      
      // Force navigation to login page to ensure a clean slate
      window.location.href = '/login';
    } catch (error) {
      console.error('Logout API call failed:', error);
      // Continue with local logout even if API fails
      setUser(null);
      setLoading(true);
      console.log('Loading set to true after logout error');
      console.log('Performing auth check after logout error');
      // Force a fresh auth check after a brief delay to ensure state is properly reset
      setTimeout(() => {
        checkAuth();
      }, 10);
      console.log('Logout complete after error, navigating to login page');
      window.location.href = '/login';
    }
  };

  return (
    <AuthContext.Provider value={{
      user,
      loading,
      login,
      logout,
      checkAuth
    }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
