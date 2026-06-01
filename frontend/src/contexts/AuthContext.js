import React, { createContext, useContext, useEffect, useState } from 'react';
import { getFirebaseAuth, isFirebaseConfigured } from '@/lib/firebase';
import axios from 'axios';

const AuthContext = createContext(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [userDetails, setUserDetails] = useState(null);
  const [loading, setLoading] = useState(true);
  const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

  useEffect(() => {
    if (!isFirebaseConfigured()) {
      console.warn('Firebase is not configured. Authentication features will not work.');
      setLoading(false);
      return;
    }

    let unsubscribe;
    
    // Lazy import to avoid Firebase initialization until needed
    import('firebase/auth').then(({ onAuthStateChanged }) => {
      const auth = getFirebaseAuth();
      if (!auth) {
        setLoading(false);
        return;
      }

      unsubscribe = onAuthStateChanged(auth, async (firebaseUser) => {
        if (firebaseUser) {
          setUser(firebaseUser);
          
          try {
            const token = await firebaseUser.getIdToken();
            const response = await axios.post(`${API}/auth/verify-token`, { token });
            setUserDetails(response.data.user);
          } catch (error) {
            console.error('Error fetching user details:', error);
          }
        } else {
          setUser(null);
          setUserDetails(null);
        }
        setLoading(false);
      });
    });

    return () => {
      if (unsubscribe) unsubscribe();
    };
  }, []);

  const signOut = async () => {
    if (!isFirebaseConfigured()) return;
    
    const { signOut: firebaseSignOut } = await import('firebase/auth');
    const auth = getFirebaseAuth();
    if (auth) {
      await firebaseSignOut(auth);
    }
  };

  const value = {
    user,
    userDetails,
    loading,
    signOut,
    isAuthenticated: !!user,
    isSuperAdmin: userDetails?.role === 'super_admin',
    isDairyAdmin: userDetails?.role === 'dairy_admin',
    isFirebaseReady: isFirebaseConfigured()
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
