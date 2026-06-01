import axios from 'axios';
import { getFirebaseAuth, isFirebaseConfigured } from '@/lib/firebase';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Create axios instance with interceptor
const apiClient = axios.create({
  baseURL: API,
});

// Request interceptor to add Firebase token
apiClient.interceptors.request.use(async (config) => {
  if (isFirebaseConfigured()) {
    const auth = getFirebaseAuth();
    const user = auth?.currentUser;
    if (user) {
      const token = await user.getIdToken();
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export { apiClient, API };
export default apiClient;
