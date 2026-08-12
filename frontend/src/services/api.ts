import axios from "axios";
import type { InternalAxiosRequestConfig } from "axios";

const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

const api = axios.create({
  baseURL: API_BASE_URL,
});

// Interceptor to attach JWT token
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem("smart_waste_token");
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}, (error: any) => {
  return Promise.reject(error);
});

export const authService = {
  login: async (username: string, password: string) => {
    const params = new URLSearchParams();
    params.append("username", username);
    params.append("password", password);
    const response = await api.post("/auth/login", params, {
      headers: { "Content-Type": "application/x-www-form-urlencoded" }
    });
    if (response.data.access_token) {
      localStorage.setItem("smart_waste_token", response.data.access_token);
    }
    return response.data;
  },
  register: async (data: any) => {
    const response = await api.post("/auth/register", data);
    return response.data;
  },
  getMe: async () => {
    const response = await api.get("/auth/me");
    return response.data;
  },
  logout: () => {
    localStorage.removeItem("smart_waste_token");
  }
};

export const customerService = {
  getSchedule: async () => {
    const response = await api.get("/customer/schedule");
    return response.data;
  },
  getComplaints: async () => {
    const response = await api.get("/customer/complaints");
    return response.data;
  },
  createComplaint: async (data: any) => {
    const response = await api.post("/customer/complaints", data);
    return response.data;
  },
  getBookings: async () => {
    const response = await api.get("/customer/bookings");
    return response.data;
  },
  createBooking: async (data: any) => {
    const response = await api.post("/customer/bookings", data);
    return response.data;
  },
  rateBooking: async (bookingId: number, rating: number, feedback: string) => {
    const response = await api.post(`/customer/bookings/${bookingId}/rate`, { rating, feedback });
    return response.data;
  },
  getTruckLocation: async (jobId: number) => {
    const response = await api.get(`/customer/truck-tracking/${jobId}`);
    return response.data;
  }
};

export const driverService = {
  updateStatus: async (statusStr: string) => {
    const response = await api.patch(`/driver/status?status_str=${statusStr}`);
    return response.data;
  },
  getJobs: async () => {
    const response = await api.get("/driver/jobs");
    return response.data;
  },
  updateJobStatus: async (jobId: number, jobStatus: string) => {
    const response = await api.patch(`/driver/jobs/${jobId}/status?job_status=${jobStatus}`);
    return response.data;
  },
  reportDelay: async (jobId: number, delayReason: string, delayNotes?: string) => {
    const response = await api.post(`/driver/jobs/${jobId}/delay`, { delay_reason: delayReason, delay_notes: delayNotes });
    return response.data;
  },
  updateLocation: async (lat: number, lng: number, speed: number, heading: number) => {
    const response = await api.post("/driver/location", { latitude: lat, longitude: lng, speed, heading });
    return response.data;
  },
  getAccountability: async () => {
    const response = await api.get("/driver/accountability");
    return response.data;
  }
};

export const adminService = {
  getKPIMetrics: async () => {
    const response = await api.get("/admin/dashboard/kpis");
    return response.data;
  },
  getLiveTrucks: async () => {
    const response = await api.get("/admin/trucks/live");
    return response.data;
  },
  getTruckLocation: async (truckId: number) => {
    const response = await api.get(`/admin/trucks/${truckId}/location`);
    return response.data;
  },
  getComplaints: async () => {
    const response = await api.get("/admin/complaints");
    return response.data;
  },
  verifyComplaint: async (complaintId: number, isViolation: boolean, adminNotes: string, warningReason?: string) => {
    const response = await api.post(`/admin/complaints/${complaintId}/verify`, {
      is_violation: isViolation,
      admin_notes: adminNotes,
      warning_reason: warningReason
    });
    return response.data;
  },
  getPendingBookings: async () => {
    const response = await api.get("/admin/bookings/pending");
    return response.data;
  },
  getRecommendations: async (bookingId: number) => {
    const response = await api.get(`/admin/bookings/${bookingId}/recommend`);
    return response.data;
  },
  assignBooking: async (bookingId: number, truckId: number, driverId: number) => {
    const response = await api.post(`/admin/bookings/${bookingId}/assign`, {
      truck_id: truckId,
      driver_id: driverId
    });
    return response.data;
  },
  getDriverAnalytics: async () => {
    const response = await api.get("/admin/analytics/driver-performance");
    return response.data;
  },
  getSustainabilityMetrics: async () => {
    const response = await api.get("/admin/analytics/sustainability");
    return response.data;
  },
  getPolicyConfig: async () => {
    const response = await api.get("/admin/config");
    return response.data;
  },
  updatePolicyConfig: async (warningThreshold: number, penaltyDurationHours: number) => {
    const response = await api.patch("/admin/config", {
      warning_threshold: warningThreshold,
      penalty_duration_hours: penaltyDurationHours
    });
    return response.data;
  },
  getOptimizedRoutes: async () => {
    const response = await api.get("/admin/routes/optimize");
    return response.data;
  },
  getDemandForecast: async () => {
    const response = await api.get("/admin/analytics/demand-forecast");
    return response.data;
  },
  getJobDelayRisk: async (jobId: number) => {
    const response = await api.get(`/admin/jobs/${jobId}/delay-risk`);
    return response.data;
  }
};

export const simulatorService = {
  getStatus: async (truckId: number) => {
    const response = await api.get(`/simulator/status/${truckId}`);
    return response.data;
  },
  control: async (truckId: number, action: string, speedMultiplier?: number) => {
    const response = await api.post(`/simulator/control/${truckId}?action=${action}${speedMultiplier ? `&speed_multiplier=${speedMultiplier}` : ""}`);
    return response.data;
  },
  tick: async (truckId: number) => {
    const response = await api.post(`/simulator/tick/${truckId}`);
    return response.data;
  }
};

export const notificationService = {
  getNotifications: async () => {
    const response = await api.get("/notifications");
    return response.data;
  }
};

export const logsService = {
  getLogs: async () => {
    const response = await api.get("/logs");
    return response.data;
  }
};
