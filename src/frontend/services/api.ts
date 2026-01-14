import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:3001';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

/**
 * Fetch metrics from the API
 */
export const fetchMetrics = async () => {
  try {
    const response = await apiClient.get('/metrics');
    return response.data;
  } catch (error) {
    console.error('Error fetching metrics:', error);
    throw error;
  }
};

/**
 * Fetch processing statistics
 */
export const fetchProcessingStats = async () => {
  try {
    const response = await apiClient.get('/stats');
    return response.data;
  } catch (error) {
    console.error('Error fetching stats:', error);
    throw error;
  }
};

/**
 * Ingest data via API
 */
export const ingestData = async (data: any) => {
  try {
    const response = await apiClient.post('/ingest', { data });
    return response.data;
  } catch (error) {
    console.error('Error ingesting data:', error);
    throw error;
  }
};

/**
 * Fetch reports
 */
export const fetchReports = async (type: 'daily' | 'weekly' = 'daily') => {
  try {
    const response = await apiClient.get(`/reports?type=${type}`);
    return response.data;
  } catch (error) {
    console.error('Error fetching reports:', error);
    throw error;
  }
};

export default apiClient;
