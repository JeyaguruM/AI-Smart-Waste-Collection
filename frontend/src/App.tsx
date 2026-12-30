import React, { useState, useEffect } from "react";
import { 
  MapPin, AlertTriangle, Truck, Clock, BarChart3, Calendar, ListTodo, ShieldAlert,
  User, LogOut, CheckCircle2, ChevronRight, X, ShieldCheck, Sparkles, Leaf, Wrench
} from "lucide-react";
import { 
  MapContainer, TileLayer, Marker, Popup, useMap 
} from "react-leaflet";
import L from "leaflet";

import { 
  authService, customerService, driverService, adminService, simulatorService, notificationService, logsService 
} from "./services/api";

// Custom Leaflet Markers using HTML/CSS
const customerMarkerIcon = L.divIcon({
  html: `<div style="background-color: #38bdf8; width: 16px; height: 16px; border-radius: 50%; border: 3px solid #0f172a; box-shadow: 0 0 8px #38bdf8;"></div>`,
  className: "custom-leaflet-marker",
  iconSize: [16, 16],
  iconAnchor: [8, 8]
});

const truckMarkerIcon = L.divIcon({
  html: `<div style="font-size: 26px; filter: drop-shadow(0 2px 6px rgba(0,0,0,0.6)); text-shadow: 0 0 10px rgba(56, 189, 248, 0.4)">🚛</div>`,
  className: "custom-leaflet-marker",
  iconSize: [30, 30],
  iconAnchor: [15, 15]
});

const depotMarkerIcon = L.divIcon({
  html: `<div style="background-color: #10b981; width: 18px; height: 18px; border-radius: 4px; border: 3px solid #0f172a; box-shadow: 0 0 12px #10b981;"></div>`,
  className: "custom-leaflet-marker",
  iconSize: [18, 18],
  iconAnchor: [9, 9]
});

// Helper component to center map dynamically
function MapRecenter({ center }: { center: [number, number] }) {
  const map = useMap();
  useEffect(() => {
    map.setView(center, map.getZoom());
  }, [center, map]);
  return null;
}

export default function App() {
  const [user, setUser] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("dashboard");
  const [notifications, setNotifications] = useState<any[]>([]);
  const [notifTrigger, setNotifTrigger] = useState(0);

  // Authentication check on mount
  useEffect(() => {
    const token = localStorage.getItem("smart_waste_token");
    if (token) {
      authService.getMe()
        .then((profile) => {
          setUser(profile);
          setLoading(false);
        })
        .catch(() => {
          authService.logout();
          setLoading(false);
        });
    } else {
      setLoading(false);
    }
  }, []);

  // Notifications pull interval
  useEffect(() => {
    if (!user) return;
    const fetchNotifications = () => {
      notificationService.getNotifications()
        .then((data) => setNotifications(data))
        .catch(() => {});
    };
    fetchNotifications();
    const interval = setInterval(fetchNotifications, 6000);
    return () => clearInterval(interval);
  }, [user, notifTrigger]);

  const handleLogout = () => {
    authService.logout();
    setUser(null);
    setActiveTab("dashboard");
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0b0f19] flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-sky-400"></div>
      </div>
    );
  }

  if (!user) {
    return <LoginView onLogin={(usr) => { setUser(usr); setNotifTrigger(prev => prev + 1); }} />;
  }

  return (
    <div className="min-h-screen bg-[#0b0f19] text-slate-100 flex flex-col md:flex-row">
      {/* Sidebar Navigation */}
      <Sidebar 
        role={user.role} 
        fullName={user.full_name || user.username} 
        activeTab={activeTab} 
        onTabChange={setActiveTab} 
        onLogout={handleLogout} 
      />

      {/* Main Workspace */}
      <div className="flex-1 flex flex-col overflow-y-auto max-h-screen p-4 md:p-8">
        <Header username={user.full_name || user.username} role={user.role} notifications={notifications} />

        {user.role === "CUSTOMER" && <CustomerPortal activeTab={activeTab} onNavigate={setActiveTab} />}
        {user.role === "DRIVER" && <DriverPortal activeTab={activeTab} />}
        {user.role === "ADMIN" && <AdminPortal activeTab={activeTab} onNavigate={setActiveTab} />}
      </div>
    </div>
  );
}

// ==========================================
// 1. HEADER COMPONENT
// ==========================================
function Header({ username, role, notifications }: { username: string; role: string; notifications: any[] }) {
  const [showDropdown, setShowDropdown] = useState(false);
  const unread = notifications.filter(n => !n.is_read);

  return (
    <div className="flex items-center justify-between mb-8 pb-4 border-b border-slate-800">
      <div>
        <h1 className="text-xl md:text-2xl font-bold bg-gradient-to-r from-sky-400 via-purple-400 to-emerald-400 bg-clip-text text-transparent">
          🗑️ SmartWaste AI
        </h1>
        <p className="text-xs md:text-sm text-slate-400">Digital waste management control hub</p>
      </div>

      <div className="flex items-center gap-4 relative">
        {/* Notification Bell */}
        <button 
          onClick={() => setShowDropdown(!showDropdown)}
          className="relative p-2 bg-slate-800/80 rounded-xl hover:bg-slate-700/80 transition-colors"
        >
          <Clock className="w-5 h-5 text-slate-300" />
          {unread.length > 0 && (
            <span className="absolute -top-1 -right-1 w-5 h-5 bg-rose-500 rounded-full flex items-center justify-center text-[10px] font-bold text-white">
              {unread.length}
            </span>
          )}
        </button>

        {showDropdown && (
          <div className="absolute right-0 top-12 w-80 bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl p-4 z-50 max-h-96 overflow-y-auto">
            <div className="flex items-center justify-between mb-3 pb-2 border-b border-slate-800">
              <span className="text-xs font-semibold text-slate-400">System Logs & Updates</span>
              {unread.length > 0 && <span className="text-[10px] text-sky-400 bg-sky-950 px-2 py-0.5 rounded-full">New Alerts</span>}
            </div>
            {notifications.length === 0 ? (
              <p className="text-xs text-slate-500 text-center py-4">No recent notifications</p>
            ) : (
              <div className="flex flex-col gap-2">
                {notifications.map((n) => (
                  <div key={n.id} className={`p-2.5 rounded-xl border text-xs transition-colors ${n.is_read ? 'bg-slate-950/40 border-slate-900/60' : 'bg-slate-800/50 border-slate-700/60'}`}>
                    <div className="font-semibold text-slate-200 mb-1">{n.title}</div>
                    <div className="text-slate-400 leading-normal">{n.message}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        <div className="hidden md:flex flex-col text-right">
          <span className="text-sm font-semibold text-slate-200">{username}</span>
          <span className="text-[10px] text-sky-400 uppercase tracking-widest font-bold">{role}</span>
        </div>
      </div>
    </div>
  );
}

// ==========================================
// 2. SIDEBAR COMPONENT
// ==========================================
interface SidebarProps {
  role: string;
  fullName: string;
  activeTab: string;
  onTabChange: (tab: string) => void;
  onLogout: () => void;
}
function Sidebar({ role, fullName, activeTab, onTabChange, onLogout }: SidebarProps) {
  const getTabs = () => {
    if (role === "CUSTOMER") {
      return [
        { id: "dashboard", label: "Dashboard", icon: BarChart3 },
        { id: "tracking", label: "Track Truck", icon: Truck },
        { id: "booking", label: "Cleanup Booking", icon: Calendar },
        { id: "complaints", label: "Complaints Tracker", icon: ShieldAlert },
      ];
    } else if (role === "DRIVER") {
      return [
        { id: "dashboard", label: "Task Board", icon: ListTodo },
        { id: "accountability", label: "Driver Log", icon: ShieldCheck },
      ];
    } else {
      return [
        { id: "dashboard", label: "KPI Panel", icon: BarChart3 },
        { id: "live_map", label: "Live Telemetry Map", icon: MapPin },
        { id: "maintenance", label: "Fleet Maintenance", icon: Wrench },
        { id: "bookings", label: "Event Cleanups", icon: Calendar },
        { id: "complaints", label: "Complaint Investigator", icon: ShieldAlert },
        { id: "analytics", label: "Fleet Rankings", icon: ListTodo },
        { id: "sustainability", label: "Sustainability Report", icon: Leaf },
        { id: "audit_logs", label: "Operations Audit", icon: Clock },
      ];
    }
  };

  return (
    <div className="w-full md:w-64 bg-[#0f172a] border-r border-slate-800/80 flex flex-col p-6">
      <div className="flex items-center gap-3 mb-8">
        <div className="w-10 h-10 bg-gradient-to-tr from-sky-400 to-purple-500 rounded-xl flex items-center justify-center font-bold text-lg text-white shadow-lg shadow-sky-950/50">
          SW
        </div>
        <div>
          <span className="font-bold text-slate-200 block text-sm">SmartWaste Operations</span>
          <span className="text-[10px] text-slate-500 font-medium">Chennai Hub v1.0</span>
        </div>
      </div>

      <nav className="flex-1 flex flex-col gap-1.5">
        {getTabs().map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => onTabChange(tab.id)}
              className={`flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition-all duration-200 ${
                isActive 
                  ? "bg-gradient-to-r from-sky-500/20 to-purple-500/20 text-sky-400 border-l-4 border-sky-400 shadow-md"
                  : "text-slate-400 hover:bg-slate-800/40 hover:text-slate-200"
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="mt-auto pt-6 border-t border-slate-800 flex flex-col gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-full bg-slate-800 flex items-center justify-center">
            <User className="w-4 h-4 text-slate-400" />
          </div>
          <div className="flex-1 overflow-hidden">
            <span className="text-xs font-semibold text-slate-300 block truncate">{fullName}</span>
            <span className="text-[9px] text-slate-500 block uppercase font-bold tracking-widest">{role}</span>
          </div>
        </div>
        
        <button
          onClick={onLogout}
          className="flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-bold text-rose-400 bg-rose-500/10 hover:bg-rose-500/25 transition-colors mt-2"
        >
          <LogOut className="w-3.5 h-3.5" />
          <span>Exit Session</span>
        </button>
      </div>
    </div>
  );
}

// ==========================================
// 3. LOGIN VIEW
// ==========================================
function LoginView({ onLogin }: { onLogin: (usr: any) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("CUSTOMER");
  const [isRegister, setIsRegister] = useState(false);
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  // Quick select credentials for judges/demo
  const handleQuickSelect = (selRole: string) => {
    setRole(selRole);
    if (selRole === "ADMIN") {
      setUsername("admin");
      setPassword("admin123");
    } else if (selRole === "DRIVER") {
      setUsername("driver2");
      setPassword("driver123");
    } else {
      setUsername("customer1");
      setPassword("customer123");
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (isRegister) {
        // Register client profiles with standard dummy lat/lng around Chennai
        await authService.register({
          username,
          password,
          role,
          full_name: fullName,
          latitude: 13.0827 + (Math.random() - 0.5) * 0.05,
          longitude: 80.2707 + (Math.random() - 0.5) * 0.05,
          address: "Chennai City Hub",
          phone: "+91 98765 43210"
        });
        setIsRegister(false);
        setError("Account created. Please log in.");
        setLoading(false);
      } else {
        await authService.login(username, password);
        const profile = await authService.getMe();
        onLogin(profile);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || "Authentication request failed.");
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0b0f19] flex items-center justify-center p-4">
      <div className="w-full max-w-md glass-card rounded-3xl p-8 relative overflow-hidden">
        {/* Decorative ambient background */}
        <div className="absolute top-0 right-0 w-32 h-32 bg-sky-500/10 rounded-full blur-3xl"></div>
        <div className="absolute bottom-0 left-0 w-32 h-32 bg-purple-500/10 rounded-full blur-3xl"></div>

        <div className="text-center mb-6">
          <div className="w-14 h-14 bg-gradient-to-tr from-sky-400 to-purple-500 rounded-2xl flex items-center justify-center font-bold text-2xl text-white mx-auto shadow-lg shadow-sky-950/50 mb-3">
            SW
          </div>
          <h2 className="text-2xl font-extrabold text-slate-100">AI Smart Waste Collection</h2>
          <p className="text-xs text-slate-400 mt-1">
            {isRegister ? "Join the automated waste collection platform" : "Log in to access your customized dashboard"}
          </p>
        </div>

        {/* Demo Fast Logins selection */}
        {!isRegister && (
          <div className="mb-6 p-4 bg-slate-900/60 border border-slate-800 rounded-2xl">
            <span className="text-[10px] uppercase font-bold tracking-wider text-slate-500 block mb-2 text-center">
              💡 Hackathon Demo Login Presets
            </span>
            <div className="grid grid-cols-3 gap-2">
              <button 
                type="button" 
                onClick={() => handleQuickSelect("CUSTOMER")}
                className="px-2 py-1.5 bg-slate-850 hover:bg-slate-800 border border-slate-700/50 rounded-xl text-[10px] font-bold text-sky-400"
              >
                Customer 1
              </button>
              <button 
                type="button" 
                onClick={() => handleQuickSelect("DRIVER")}
                className="px-2 py-1.5 bg-slate-850 hover:bg-slate-800 border border-slate-700/50 rounded-xl text-[10px] font-bold text-purple-400"
              >
                Driver 2 (Sarah)
              </button>
              <button 
                type="button" 
                onClick={() => handleQuickSelect("ADMIN")}
                className="px-2 py-1.5 bg-slate-850 hover:bg-slate-800 border border-slate-700/50 rounded-xl text-[10px] font-bold text-emerald-400"
              >
                Admin Panel
              </button>
            </div>
          </div>
        )}

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          {isRegister && (
            <div className="flex flex-col gap-1.5">
              <label className="text-[10px] uppercase tracking-wider font-bold text-slate-400">Full Name</label>
              <input 
                type="text" 
                required 
                placeholder="e.g. Alex Smith"
                value={fullName}
                onChange={e => setFullName(e.target.value)}
                className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
              />
            </div>
          )}

          <div className="flex flex-col gap-1.5">
            <label className="text-[10px] uppercase tracking-wider font-bold text-slate-400">Username</label>
            <input 
              type="text" 
              required 
              placeholder="Enter your username"
              value={username}
              onChange={e => setUsername(e.target.value)}
              className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-[10px] uppercase tracking-wider font-bold text-slate-400">Password</label>
            <input 
              type="password" 
              required 
              placeholder="••••••••"
              value={password}
              onChange={e => setPassword(e.target.value)}
              className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
            />
          </div>

          {isRegister && (
            <div className="flex flex-col gap-1.5">
              <label className="text-[10px] uppercase tracking-wider font-bold text-slate-400">Account Type</label>
              <select 
                value={role} 
                onChange={e => setRole(e.target.value)}
                className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
              >
                <option value="CUSTOMER">Customer Profile</option>
                <option value="DRIVER">Driver Account</option>
              </select>
            </div>
          )}

          {error && <div className="text-xs text-rose-400 text-center font-semibold bg-rose-500/10 py-2.5 rounded-xl border border-rose-500/20">{error}</div>}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-gradient-to-r from-sky-500 to-purple-500 hover:from-sky-400 hover:to-purple-400 text-white font-bold py-3 px-4 rounded-xl shadow-lg shadow-sky-950/20 hover:scale-[1.01] transition-all flex items-center justify-center"
          >
            {loading ? "Authenticating..." : (isRegister ? "Submit Registration" : "Log In")}
          </button>
        </form>

        <div className="mt-6 text-center text-xs text-slate-400">
          <button 
            onClick={() => {
              // The admin login preset may have set a role that cannot be registered
              if (!isRegister && role === "ADMIN") setRole("CUSTOMER");
              setIsRegister(!isRegister);
              setError("");
            }}
            className="text-sky-400 hover:underline font-semibold"
          >
            {isRegister ? "Already have an account? Sign in" : "Create a new Customer account"}
          </button>
        </div>
      </div>
    </div>
  );
}

// ==========================================
// 4. CUSTOMER PORTAL
// ==========================================
function CustomerPortal({ activeTab, onNavigate }: { activeTab: string; onNavigate: (tab: string) => void }) {
  const [schedules, setSchedules] = useState<any[]>([]);
  const [complaints, setComplaints] = useState<any[]>([]);
  const [bookings, setBookings] = useState<any[]>([]);
  
  // States for cleanup booking wizard
  const [bookingStep, setBookingStep] = useState(1);
  const [serviceType, setServiceType] = useState("Wedding");
  const [wasteCat, setWasteCat] = useState("Mixed");
  const [wasteWeight, setWasteWeight] = useState(500);
  const [bookingDate, setBookingDate] = useState("");
  const [bookingTime, setBookingTime] = useState("09:00");
  const [address, setAddress] = useState("");
  const [notes, setNotes] = useState("");

  // States for complaint filing
  const [complaintCategory, setComplaintCategory] = useState("Missed collection");
  const [complaintDesc, setComplaintDesc] = useState("");
  const [complaintJobId, setComplaintJobId] = useState<string>("");

  // States for live truck tracking map
  const [activeJobToTrack, setActiveJobToTrack] = useState<any>(null);
  const [trackingLocation, setTrackingLocation] = useState<any>(null);
  const [trackingInterval, setTrackingInterval] = useState<any>(null);
  const [trackingMeta, setTrackingMeta] = useState<any>(null);
  const [selectedSimZone, setSelectedSimZone] = useState("");

  const CHENNAI_ZONES: { [key: string]: { name: string; lat: number; lng: number } } = {
    adyar: { name: "Adyar", lat: 13.0012, lng: 80.2565 },
    anna_nagar: { name: "Anna Nagar", lat: 13.0850, lng: 80.2101 },
    t_nagar: { name: "T. Nagar", lat: 13.0418, lng: 80.2341 },
    mylapore: { name: "Mylapore", lat: 13.0330, lng: 80.2685 },
    velachery: { name: "Velachery", lat: 12.9756, lng: 80.2206 },
    nungambakkam: { name: "Nungambakkam", lat: 13.0597, lng: 80.2425 },
    guindy: { name: "Guindy", lat: 13.0067, lng: 80.2206 },
    tambaram: { name: "Tambaram", lat: 12.9229, lng: 80.1275 },
    royapettah: { name: "Royapettah", lat: 13.0513, lng: 80.2626 },
    besant_nagar: { name: "Besant Nagar", lat: 13.0003, lng: 80.2667 },
  };

  const handleStartSimDispatch = () => {
    const zone = CHENNAI_ZONES[selectedSimZone];
    if (!zone) return;
    const mockJob = {
      id: 999,
      truck_id: 1,
      latitude: zone.lat,
      longitude: zone.lng,
      service_type: `${zone.name} Dispatch`,
      status: "En Route"
    };
    handleStartTracking(mockJob);
  };

  // Ratings
  const [showRatingModal, setShowRatingModal] = useState(false);
  const [ratingBookingId, setRatingBookingId] = useState<number | null>(null);
  const [ratingVal, setRatingVal] = useState(5);
  const [ratingFeedback, setRatingFeedback] = useState("");
  const [logs, setLogs] = useState<any[]>([]);

  const refreshData = () => {
    customerService.getSchedule().then(setSchedules).catch(() => {});
    customerService.getComplaints().then(setComplaints).catch(() => {});
    customerService.getBookings().then(setBookings).catch(() => {});
    logsService.getLogs().then(setLogs).catch(() => {});
  };

  useEffect(() => {
    refreshData();
  }, []);

  // Stop tracking simulation on unmount
  useEffect(() => {
    return () => {
      if (trackingInterval) clearInterval(trackingInterval);
    };
  }, [trackingInterval]);

  const handleStartTracking = (job: any) => {
    setActiveJobToTrack(job);
    onNavigate("tracking");
    
    // Call simulator status
    const pollStatus = () => {
      // First tick the simulation to simulate live movement
      simulatorService.tick(job.truck_id || 1)
        .then(() => simulatorService.getStatus(job.truck_id || 1))
        .then((data) => {
          setTrackingLocation([data.latitude, data.longitude]);
          setTrackingMeta(data);
        })
        .catch(() => {});
    };
    
    // Play simulation
    simulatorService.control(job.truck_id || 1, "play", 2.0).catch(() => {});
    
    pollStatus();
    const interval = setInterval(pollStatus, 2000);
    setTrackingInterval(interval);
  };

  const handleStopTracking = () => {
    if (trackingInterval) {
      clearInterval(trackingInterval);
      setTrackingInterval(null);
    }
    if (activeJobToTrack) {
      simulatorService.control(activeJobToTrack.truck_id || 1, "pause").catch(() => {});
    }
    setActiveJobToTrack(null);
    setTrackingLocation(null);
    setTrackingMeta(null);
    setSelectedSimZone("");
  };

  // Submit Complaint
  const handleComplaintSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await customerService.createComplaint({
        category: complaintCategory,
        description: complaintDesc,
        job_id: complaintJobId ? parseInt(complaintJobId) : null
      });
      setComplaintDesc("");
      setComplaintJobId("");
      refreshData();
      alert("Complaint submitted successfully. Our AI system has prioritized the ticket.");
    } catch {
      alert("Error submitting complaint");
    }
  };

  // Calculate pricing estimates
  const getPricingEstimate = () => {
    const base = 500.00;
    const distance_est = 250.00;
    const weight_surcharge = round(wasteWeight * 0.5, 2);
    return {
      base,
      distance: distance_est + weight_surcharge,
      total: base + distance_est + weight_surcharge
    };
  };

  // Submit Cleanup Booking
  const handleBookingSubmit = async () => {
    try {
      await customerService.createBooking({
        service_type: serviceType,
        waste_category: wasteCat,
        estimated_waste_weight_kg: parseFloat(wasteWeight.toString()),
        latitude: 13.0827 + (Math.random() - 0.5) * 0.05,
        longitude: 80.2707 + (Math.random() - 0.5) * 0.05,
        address,
        booking_date: bookingDate,
        booking_time: `${bookingTime}:00`,
        notes
      });
      setBookingStep(3);
      refreshData();
    } catch {
      alert("Error booking cleanup");
    }
  };

  const triggerRating = (bookingId: number) => {
    setRatingBookingId(bookingId);
    setShowRatingModal(true);
  };

  const submitRating = async () => {
    if (!ratingBookingId) return;
    try {
      await customerService.rateBooking(ratingBookingId, ratingVal, ratingFeedback);
      setShowRatingModal(false);
      setRatingBookingId(null);
      setRatingFeedback("");
      refreshData();
      alert("Thank you for your rating!");
    } catch {
      alert("Error submitting review");
    }
  };

  // Helper rounding function
  function round(val: number, decimals: number): number {
    const scalar = Math.pow(10, decimals);
    return Math.round(val * scalar) / scalar;
  }

  return (
    <div>
      {/* 4.1 CUSTOMER DASHBOARD */}
      {activeTab === "dashboard" && (
        <div className="flex flex-col gap-6">
          {/* Main welcome alert card */}
          <div className="p-6 bg-gradient-to-r from-sky-600/30 to-purple-600/30 border border-sky-500/20 rounded-3xl flex items-center justify-between">
            <div>
              <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-sky-400 animate-pulse" /> Welcome back!
              </h3>
              <p className="text-xs text-slate-400 mt-1 max-w-md">
                Monitor your weekly collection schedule or request an instant cleanup mini-truck for community gatherings or parties.
              </p>
            </div>
            <button 
              onClick={() => { setBookingStep(1); onNavigate("booking"); }}
              className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-extrabold px-5 py-2.5 rounded-xl text-xs shadow-lg transition-transform hover:scale-105"
            >
              + Book Cleanup
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {/* Next Collection Schedule Card */}
            <div className="glass-card rounded-2xl p-6">
              <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">🗓️ Upcoming Pickups</span>
              {schedules.length === 0 ? (
                <p className="text-xs text-slate-400 mt-4">No collection scheduled yet.</p>
              ) : (
                <div className="flex flex-col gap-3 mt-4">
                  {schedules.map((s) => (
                    <div key={s.id} className="p-3 bg-slate-950/50 rounded-xl flex items-center justify-between border border-slate-900">
                      <div>
                        <span className="font-semibold text-xs text-slate-200 block">
                          {["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][s.day_of_week]}
                        </span>
                        <span className="text-[10px] text-slate-400">{s.collection_point_name || "Point A"}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <Clock className="w-3.5 h-3.5 text-sky-400" />
                        <span className="text-xs text-sky-400 font-bold">{s.scheduled_time}</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Active Bookings Card */}
            <div className="glass-card rounded-2xl p-6">
              <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">🚛 Cleanup Bookings</span>
              {bookings.length === 0 ? (
                <p className="text-xs text-slate-400 mt-4">No active cleanup bookings.</p>
              ) : (
                <div className="flex flex-col gap-3 mt-4">
                  {bookings.slice(0, 3).map((b) => (
                    <div key={b.id} className="p-3 bg-slate-950/50 rounded-xl flex items-center justify-between border border-slate-900">
                      <div>
                        <span className="font-semibold text-xs text-slate-200 block">{b.service_type} Cleanup</span>
                        <span className="text-[9px] text-slate-400">{b.booking_date} | {b.address.split(",")[0]}</span>
                      </div>
                      <div className="flex flex-col items-end gap-1.5">
                        <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full uppercase ${
                          b.status === "Completed" ? "bg-emerald-950 text-emerald-400" : "bg-sky-950 text-sky-400 animate-pulse"
                        }`}>
                          {b.status}
                        </span>
                        {b.status === "En Route" && (
                          <button 
                            onClick={() => handleStartTracking(b)}
                            className="bg-sky-500 hover:bg-sky-400 text-slate-950 text-[9px] font-extrabold px-2 py-0.5 rounded"
                          >
                            Track Live
                          </button>
                        )}
                        {b.status === "Completed" && !b.rating && (
                          <button 
                            onClick={() => triggerRating(b.id)}
                            className="text-sky-400 hover:underline text-[10px] font-bold"
                          >
                            ⭐ Rate Job
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* AI Notification Alert Center */}
            <div className="glass-card rounded-2xl p-6">
              <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">📢 Issue Reporting</span>
              <p className="text-xs text-slate-400 mt-3 mb-4">
                Did our collection crew miss your location? File a complaint instantly.
              </p>
              <button 
                onClick={() => onNavigate("complaints")}
                className="w-full bg-slate-800 hover:bg-slate-700/80 text-sky-400 font-bold py-2.5 rounded-xl text-xs flex items-center justify-center gap-2 border border-slate-700/40"
              >
                <AlertTriangle className="w-4 h-4 text-sky-400" />
                <span>Submit Complaint Ticket</span>
              </button>
            </div>
          </div>

          {/* 4.1.2 Personal Event Activity Audit Log */}
          <div className="glass-card rounded-2xl p-6 mt-2">
            <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">📋 My Activity Log History</span>
            {logs.length === 0 ? (
              <p className="text-xs text-slate-400 mt-4">No recent activity logs recorded.</p>
            ) : (
              <div className="flex flex-col gap-2 mt-4 max-h-60 overflow-y-auto pr-2">
                {logs.map((log) => (
                  <div key={log.id} className="p-3 bg-slate-950/40 rounded-xl flex items-center justify-between border border-slate-900/50 text-xs">
                    <div className="flex items-center gap-3">
                      <span className={`text-[8px] font-bold px-2 py-0.5 rounded uppercase shrink-0 ${
                        log.event_type === "ORDER" 
                          ? "bg-sky-950 text-sky-400 border border-sky-900/50" 
                          : (log.event_type === "WARNING" || log.event_type === "PENALTY" 
                              ? "bg-rose-950 text-rose-400 border border-rose-900/50"
                              : "bg-purple-950 text-purple-400 border border-purple-900/50")
                      }`}>
                        {log.event_type}
                      </span>
                      <span className="text-slate-300 font-medium">{log.message}</span>
                    </div>
                    <span className="text-[9px] text-slate-500 font-bold shrink-0 ml-4">
                      {new Date(log.timestamp).toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* 4.2 LIVE TRUCK TRACKING MAP */}
      {activeTab === "tracking" && (
        <div className="flex flex-col gap-4">
          <div className="flex items-center justify-between bg-slate-900 p-4 border border-slate-800 rounded-2xl">
            <div>
              <h3 className="text-sm font-bold text-slate-100">Live GPS Vehicle Tracking</h3>
              <p className="text-xs text-slate-400">
                {activeJobToTrack ? `Truck: ${trackingMeta?.truck_id || "T101"} | Driver: Sarah K.` : "No active tracking session selected"}
              </p>
            </div>
            {activeJobToTrack && (
              <button 
                onClick={handleStopTracking}
                className="bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/20 px-3 py-1.5 rounded-xl text-xs font-bold"
              >
                Disconnect Telemetry
              </button>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 h-[450px] relative rounded-2xl overflow-hidden border border-slate-800">
              <MapContainer 
                center={trackingLocation || [13.0827, 80.2707]} 
                zoom={12} 
                style={{ height: "100%", width: "100%" }}
              >
                <TileLayer
                  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                />
                {trackingLocation && (
                  <Marker position={trackingLocation} icon={truckMarkerIcon}>
                    <Popup>
                      <div className="text-slate-900 text-xs font-semibold">
                        🚛 Truck {trackingMeta?.truck_id || "T101"}<br />
                        Status: {trackingMeta?.status}
                      </div>
                    </Popup>
                  </Marker>
                )}
                {activeJobToTrack && activeJobToTrack.latitude && (
                  <Marker position={[activeJobToTrack.latitude, activeJobToTrack.longitude]} icon={customerMarkerIcon}>
                    <Popup>
                      <div className="text-slate-900 text-xs font-semibold">
                        📍 {activeJobToTrack.service_type.replace(" Dispatch", "")}
                      </div>
                    </Popup>
                  </Marker>
                )}
                {/* Depot coordinates */}
                <Marker position={[13.0827, 80.2707]} icon={depotMarkerIcon}>
                  <Popup>Chennai Depot</Popup>
                </Marker>
                <MapRecenter center={trackingLocation || [13.0827, 80.2707]} />
              </MapContainer>
            </div>

            {/* Simulation controls & Telemetry */}
            <div className="flex flex-col gap-6">
              {/* Dispatch Selector Card */}
              <div className="glass-card rounded-2xl p-6 flex flex-col gap-4">
                <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Simulation Selector</span>
                <p className="text-[11px] text-slate-400 leading-normal">
                  Select a neighborhood in Chennai to simulate dispatching an AI-routed collection vehicle to your location.
                </p>
                <div className="flex flex-col gap-2">
                  <label className="text-[9px] uppercase font-extrabold text-slate-400">Neighborhood</label>
                  <select 
                    value={selectedSimZone} 
                    onChange={e => setSelectedSimZone(e.target.value)}
                    className="bg-slate-900 border border-slate-800 rounded-xl px-3 py-2.5 text-xs focus:outline-none focus:border-sky-500"
                  >
                    <option value="">-- Select Chennai Area --</option>
                    <option value="adyar">Adyar</option>
                    <option value="anna_nagar">Anna Nagar</option>
                    <option value="t_nagar">T. Nagar</option>
                    <option value="mylapore">Mylapore</option>
                    <option value="velachery">Velachery</option>
                    <option value="nungambakkam">Nungambakkam</option>
                    <option value="guindy">Guindy</option>
                    <option value="tambaram">Tambaram</option>
                    <option value="royapettah">Royapettah</option>
                    <option value="besant_nagar">Besant Nagar</option>
                  </select>
                </div>
                <button
                  disabled={!selectedSimZone}
                  onClick={handleStartSimDispatch}
                  className={`w-full font-extrabold py-2.5 rounded-xl text-xs transition-transform ${
                    selectedSimZone 
                      ? "bg-sky-500 hover:bg-sky-400 text-slate-950 hover:scale-[1.02]" 
                      : "bg-slate-800 text-slate-600 cursor-not-allowed"
                  }`}
                >
                  Start Simulation Tracking
                </button>
              </div>

              {/* Telemetry Logs Card */}
              <div className="glass-card rounded-2xl p-6 flex flex-col gap-4">
                <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Collection Telemetry</span>
                
                {trackingMeta ? (
                  <div className="flex flex-col gap-4">
                    <div className="p-4 bg-slate-950/50 rounded-xl border border-slate-900 text-xs">
                      <div className="flex justify-between mb-2">
                        <span className="text-slate-400">Status</span>
                        <span className="font-semibold text-sky-400">{trackingMeta.status}</span>
                      </div>
                      <div className="flex justify-between mb-2">
                        <span className="text-slate-400">Estimated ETA</span>
                        <span className="font-semibold text-slate-200">{trackingMeta.eta_minutes} mins</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-400">Distance Remaining</span>
                        <span className="font-semibold text-slate-200">{trackingMeta.distance_remaining_km} km</span>
                      </div>
                    </div>

                    <div className="p-3 bg-sky-950/20 border border-sky-800/20 rounded-xl text-xs flex items-center gap-3">
                      <Clock className="w-5 h-5 text-sky-400 shrink-0" />
                      <p className="text-sky-300 leading-normal">
                        GPS simulation updates coordinates every 2 seconds. Multiplier set to 2.0x.
                      </p>
                    </div>
                  </div>
                ) : (
                  <div className="p-4 bg-slate-950/20 border border-dashed border-slate-850 rounded-xl text-center">
                    <p className="text-xs text-slate-500">
                      Select a neighborhood above and click "Start Simulation Tracking" to view live telemetry logs.
                    </p>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 4.3 CLEANUP BOOKING FLOW */}
      {activeTab === "booking" && (
        <div className="glass-card rounded-3xl p-6 md:p-8 max-w-2xl mx-auto">
          <div className="flex items-center gap-3 mb-6 pb-4 border-b border-slate-800">
            <Calendar className="w-6 h-6 text-sky-400" />
            <h2 className="text-xl font-bold">On-Demand Cleanup Booking</h2>
          </div>

          {/* Stepper indicator */}
          <div className="flex items-center justify-between mb-8 text-xs font-bold text-slate-400">
            <span className={bookingStep >= 1 ? "text-sky-400" : ""}>1. Details</span>
            <ChevronRight className="w-4 h-4" />
            <span className={bookingStep >= 2 ? "text-sky-400" : ""}>2. Estimate</span>
            <ChevronRight className="w-4 h-4" />
            <span className={bookingStep >= 3 ? "text-sky-400" : ""}>3. Complete</span>
          </div>

          {bookingStep === 1 && (
            <div className="flex flex-col gap-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="flex flex-col gap-1.5">
                  <label className="text-[10px] uppercase font-bold text-slate-400">Event/Service Type</label>
                  <select 
                    value={serviceType} 
                    onChange={e => setServiceType(e.target.value)}
                    className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
                  >
                    <option value="Wedding">Wedding / Reception</option>
                    <option value="Community event">Community Gathering</option>
                    <option value="Political campaign">Political Rally / Campaign</option>
                    <option value="Birthday party">Birthday Party</option>
                    <option value="Commercial cleanup">Commercial Site Cleanup</option>
                  </select>
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="text-[10px] uppercase font-bold text-slate-400">Waste Category</label>
                  <select 
                    value={wasteCat} 
                    onChange={e => setWasteCat(e.target.value)}
                    className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
                  >
                    <option value="Mixed">Mixed Waste</option>
                    <option value="Organic">Organic / Food Waste</option>
                    <option value="Recyclable">Recyclable Products</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-4">
                <div className="flex flex-col gap-1.5 col-span-2">
                  <label className="text-[10px] uppercase font-bold text-slate-400">Expected Date</label>
                  <input 
                    type="date" 
                    required 
                    value={bookingDate}
                    onChange={e => setBookingDate(e.target.value)}
                    className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
                  />
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="text-[10px] uppercase font-bold text-slate-400">Time</label>
                  <input 
                    type="time" 
                    required 
                    value={bookingTime}
                    onChange={e => setBookingTime(e.target.value)}
                    className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
                  />
                </div>
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] uppercase font-bold text-slate-400">Estimated Waste Weight (kg)</label>
                <input 
                  type="number" 
                  min={100}
                  max={10000}
                  value={wasteWeight}
                  onChange={e => setWasteWeight(parseInt(e.target.value))}
                  className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] uppercase font-bold text-slate-400">Location Address</label>
                <input 
                  type="text" 
                  placeholder="Enter full cleanup event address"
                  value={address}
                  onChange={e => setAddress(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] uppercase font-bold text-slate-400">Additional Instructions</label>
                <textarea 
                  rows={2}
                  placeholder="Special requests or entrance locations..."
                  value={notes}
                  onChange={e => setNotes(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
                />
              </div>

              <button
                type="button"
                onClick={() => {
                  if (!bookingDate || !address) {
                    alert("Please enter booking date and address");
                    return;
                  }
                  setBookingStep(2);
                }}
                className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold py-3 px-4 rounded-xl mt-4 text-sm"
              >
                Calculate Price Estimate
              </button>
            </div>
          )}

          {bookingStep === 2 && (
            <div className="flex flex-col gap-6">
              <div className="p-4 bg-slate-950/60 border border-slate-850 rounded-2xl">
                <h4 className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-3">Estimated Invoice</h4>
                <div className="flex flex-col gap-2 text-sm text-slate-300">
                  <div className="flex justify-between">
                    <span>Base Service Charge</span>
                    <span>₹{getPricingEstimate().base}</span>
                  </div>
                  <div className="flex justify-between pb-3 border-b border-slate-800/80">
                    <span>Distance & Waste Volume Fees</span>
                    <span>₹{getPricingEstimate().distance}</span>
                  </div>
                  <div className="flex justify-between font-extrabold text-slate-100 pt-1 text-base">
                    <span>Total Estimated Amount</span>
                    <span className="text-sky-400">₹{getPricingEstimate().total}</span>
                  </div>
                </div>
                <span className="text-[9px] text-slate-500 block mt-4 text-center">
                  ⚠️ Note: This is simulated demo pricing for presentation purposes only.
                </span>
              </div>

              <div className="flex gap-4">
                <button
                  onClick={() => setBookingStep(1)}
                  className="flex-1 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold py-3 rounded-xl text-sm"
                >
                  Back
                </button>
                <button
                  onClick={handleBookingSubmit}
                  className="flex-1 bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold py-3 rounded-xl text-sm"
                >
                  Confirm Booking
                </button>
              </div>
            </div>
          )}

          {bookingStep === 3 && (
            <div className="text-center py-6 flex flex-col items-center gap-4">
              <CheckCircle2 className="w-16 h-16 text-emerald-400 animate-bounce" />
              <div>
                <h3 className="text-lg font-bold text-slate-100">Booking Successfully Filed!</h3>
                <p className="text-xs text-slate-400 mt-2">
                  Our system AI will analyze closest vehicle telemetry and assign a truck within 5 minutes.
                </p>
              </div>
              <button
                onClick={() => {
                  setBookingStep(1);
                  setAddress("");
                  onNavigate("dashboard");
                }}
                className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-extrabold px-6 py-2.5 rounded-xl text-xs mt-4"
              >
                Go to Dashboard
              </button>
            </div>
          )}
        </div>
      )}

      {/* 4.4 COMPLAINTS TRACKER */}
      {activeTab === "complaints" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* File New Complaint */}
          <div className="glass-card rounded-3xl p-6">
            <h3 className="text-sm font-bold text-slate-200 mb-4 pb-2 border-b border-slate-800 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-sky-400" />
              <span>File Complaint Ticket</span>
            </h3>

            <form onSubmit={handleComplaintSubmit} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] uppercase font-bold text-slate-400">Category</label>
                <select 
                  value={complaintCategory}
                  onChange={e => setComplaintCategory(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
                >
                  <option value="Missed collection">Missed collection</option>
                  <option value="Late truck">Late truck</option>
                  <option value="Garbage not collected completely">Garbage not collected completely</option>
                  <option value="Wrong collection location">Wrong collection location</option>
                  <option value="Driver issue">Driver issue</option>
                  <option value="Other">Other</option>
                </select>
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] uppercase font-bold text-slate-400">Optional Job Reference ID</label>
                <input 
                  type="text" 
                  placeholder="e.g. 15 (if known)"
                  value={complaintJobId}
                  onChange={e => setComplaintJobId(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] uppercase font-bold text-slate-400">Description</label>
                <textarea 
                  rows={4}
                  required
                  placeholder="Describe details: e.g. Garbage overflowing, skipped route, driver behaviour..."
                  value={complaintDesc}
                  onChange={e => setComplaintDesc(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-sky-400"
                />
              </div>

              <button
                type="submit"
                className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold py-3 rounded-xl text-sm"
              >
                File Ticket
              </button>
            </form>
          </div>

          {/* Ticket History */}
          <div className="glass-card rounded-3xl p-6">
            <h3 className="text-sm font-bold text-slate-200 mb-4 pb-2 border-b border-slate-800">
              Ticket History
            </h3>
            {complaints.length === 0 ? (
              <p className="text-xs text-slate-500 py-6 text-center">No complaints filed yet.</p>
            ) : (
              <div className="flex flex-col gap-4 max-h-[400px] overflow-y-auto pr-2">
                {complaints.map((c) => (
                  <div key={c.id} className="p-4 bg-slate-950/40 rounded-2xl border border-slate-900">
                    <div className="flex items-center justify-between mb-2">
                      <span className="font-bold text-xs text-slate-300">{c.category}</span>
                      <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full uppercase ${
                        c.status === "Verified" || c.status === "Resolved"
                          ? "bg-emerald-950 text-emerald-400"
                          : (c.status === "Rejected" ? "bg-rose-950 text-rose-450" : "bg-sky-950 text-sky-400")
                      }`}>
                        {c.status}
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 mb-3 leading-normal">{c.description}</p>
                    
                    {c.resolution && (
                      <div className="p-2.5 bg-slate-900 border-l-2 border-sky-400 rounded text-[11px] text-sky-300">
                        <strong>Resolution:</strong> {c.resolution}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* RATING MODAL */}
      {showRatingModal && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
          <div className="w-full max-w-sm bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl">
            <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-800">
              <span className="font-bold text-slate-200 text-sm">Rate Service Performance</span>
              <button onClick={() => setShowRatingModal(false)} className="text-slate-400 hover:text-slate-200">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex flex-col gap-4">
              <div className="flex flex-col gap-1">
                <label className="text-[10px] uppercase font-bold text-slate-400">Score (1 to 5 Stars)</label>
                <select 
                  value={ratingVal} 
                  onChange={e => setRatingVal(parseInt(e.target.value))}
                  className="bg-slate-950 border border-slate-850 rounded-xl px-4 py-2.5 text-sm focus:outline-none"
                >
                  <option value={5}>⭐⭐⭐⭐⭐ (Excellent)</option>
                  <option value={4}>⭐⭐⭐⭐ (Very Good)</option>
                  <option value={3}>⭐⭐⭐ (Average)</option>
                  <option value={2}>⭐⭐ (Poor)</option>
                  <option value={1}>⭐ (Unacceptable)</option>
                </select>
              </div>

              <div className="flex flex-col gap-1">
                <label className="text-[10px] uppercase font-bold text-slate-400">Optional Review Feedback</label>
                <textarea 
                  rows={3}
                  placeholder="How was the cleanup quality? Driver behavior?"
                  value={ratingFeedback}
                  onChange={e => setRatingFeedback(e.target.value)}
                  className="bg-slate-950 border border-slate-850 rounded-xl px-4 py-2.5 text-sm focus:outline-none"
                />
              </div>

              <button
                onClick={submitRating}
                className="w-full bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold py-2.5 rounded-xl text-xs mt-2"
              >
                Submit Performance Rating
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ==========================================
// 5. DRIVER PORTAL
// ==========================================
function DriverPortal({ activeTab }: { activeTab: string }) {
  const [jobs, setJobs] = useState<any[]>([]);
  const [accountability, setAccountability] = useState<any>(null);
  const [logs, setLogs] = useState<any[]>([]);
  
  // Shift controls
  // (State deleted to resolve unused variable compiler warning)

  // Selected job for action modal
  const [activeJobAction, setActiveJobAction] = useState<any>(null);
  const [showActionModal, setShowActionModal] = useState(false);
  const [delayReason, setDelayReason] = useState("Traffic congestion");
  const [delayNotes, setDelayNotes] = useState("");

  const refreshData = () => {
    driverService.getJobs().then(setJobs).catch(() => {});
    driverService.getAccountability().then(setAccountability).catch(() => {});
    logsService.getLogs().then(setLogs).catch(() => {});
  };

  useEffect(() => {
    refreshData();
  }, []);

  const handleStatusUpdate = async (jobId: number, statusStr: string) => {
    try {
      await driverService.updateJobStatus(jobId, statusStr);
      refreshData();
      setShowActionModal(false);
      setActiveJobAction(null);
      alert(`Job status updated successfully to ${statusStr}.`);
    } catch {
      alert("Error updating job status.");
    }
  };

  const handleDelaySubmit = async () => {
    if (!activeJobAction) return;
    try {
      await driverService.reportDelay(activeJobAction.id, delayReason, delayNotes);
      refreshData();
      setShowActionModal(false);
      setActiveJobAction(null);
      setDelayNotes("");
      alert("Delay report successfully logged.");
    } catch {
      alert("Error reporting delay");
    }
  };

  const handleShiftToggle = async (statusOption: string) => {
    try {
      await driverService.updateStatus(statusOption);
      alert(`Shift status changed to: ${statusOption}`);
    } catch {
      alert("Error updating shift status");
    }
  };

  return (
    <div>
      {/* 5.1 TASK BOARD */}
      {activeTab === "dashboard" && (
        <div className="flex flex-col gap-6">
          {/* Shift status toggler */}
          <div className="p-5 bg-slate-900 border border-slate-800 rounded-3xl flex items-center justify-between">
            <div>
              <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Shift Controls</span>
              <h3 className="text-sm font-bold text-slate-200 mt-1">
                Toggle your operational availability
              </h3>
            </div>
            <div className="flex gap-2">
              <button 
                onClick={() => handleShiftToggle("Available")}
                className="px-3.5 py-2 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/20 rounded-xl text-xs font-bold"
              >
                Go On-Shift
              </button>
              <button 
                onClick={() => handleShiftToggle("Offline")}
                className="px-3.5 py-2 bg-rose-500/10 hover:bg-rose-500/20 text-rose-450 border border-rose-500/20 rounded-xl text-xs font-bold"
              >
                Go Offline
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Active jobs checklist */}
            <div className="lg:col-span-2 glass-card rounded-3xl p-6">
              <h3 className="text-sm font-bold text-slate-250 mb-4 pb-2 border-b border-slate-800">
                Job Queue
              </h3>
              {jobs.length === 0 ? (
                <p className="text-xs text-slate-500 py-6 text-center">No jobs currently assigned.</p>
              ) : (
                <div className="flex flex-col gap-4">
                  {jobs.map((j) => (
                    <div key={j.id} className="p-4 bg-slate-950/40 rounded-2xl border border-slate-900 flex items-center justify-between">
                      <div>
                        <div className="flex items-center gap-3">
                          <span className="font-bold text-xs text-slate-200">Job #{j.id}</span>
                          <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full uppercase ${
                            j.status === "Collected" ? "bg-emerald-950 text-emerald-400" : "bg-sky-950 text-sky-400"
                          }`}>
                            {j.status}
                          </span>
                        </div>
                        <span className="text-[10px] text-slate-400 block mt-2">
                          Scheduled: {j.scheduled_arrival}
                        </span>
                      </div>
                      
                      {j.status !== "Collected" && (
                        <button
                          onClick={() => {
                            setActiveJobAction(j);
                            setShowActionModal(true);
                          }}
                          className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold px-3 py-1.5 rounded-xl text-xs"
                        >
                          Actions
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Performance Mini Tracker */}
            <div className="glass-card rounded-3xl p-6 flex flex-col gap-4">
              <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Accountability Tracker</span>
              <div className="p-4 bg-slate-950/60 border border-slate-850 rounded-2xl text-xs flex flex-col gap-3">
                <div className="flex justify-between">
                  <span className="text-slate-400">Total Warnings</span>
                  <span className={`font-bold ${accountability?.warning_count >= 2 ? 'text-rose-400' : 'text-slate-200'}`}>
                    {accountability?.warning_count} / 3
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Shift Penalty Assigned</span>
                  <span className="font-bold text-slate-200">+{accountability?.penalty_hours} hours</span>
                </div>
              </div>

              {accountability?.warning_count >= 3 && (
                <div className="p-3 bg-rose-950/20 border border-rose-800/20 rounded-xl text-xs flex gap-2">
                  <AlertTriangle className="w-5 h-5 text-rose-450 shrink-0" />
                  <p className="text-rose-300 leading-normal">
                    Penalty Policy Alert: You have exceeded the warning threshold limit. You must report for additional hours after shifts.
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* 5.2 ACCOUNTABILITY HISTORY */}
      {activeTab === "accountability" && (
        <div className="glass-card rounded-3xl p-6 max-w-2xl mx-auto">
          <h3 className="text-sm font-bold text-slate-250 mb-4 pb-2 border-b border-slate-800">
            Official Warning & Exoneration Log
          </h3>
          {accountability?.warnings?.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">No official warnings logged. Excellent performance record.</p>
          ) : (
            <div className="flex flex-col gap-4">
              {accountability?.warnings?.map((w: any) => (
                <div key={w.id} className="p-4 bg-slate-950/40 border border-slate-900 rounded-2xl flex flex-col gap-2">
                  <div className="flex justify-between items-center text-xs">
                    <span className="font-bold text-rose-400">Warning #{w.warning_number}</span>
                    <span className="text-[10px] text-slate-500">{w.created_at}</span>
                  </div>
                  <p className="text-xs text-slate-300 leading-normal">{w.reason}</p>
                </div>
              ))}
            </div>
          )}

          {/* Compliance & Assignment Event History */}
          <div className="mt-8 pt-6 border-t border-slate-800">
            <h4 className="text-[10px] uppercase font-bold text-slate-500 tracking-wider mb-4">📋 Shift & Penalty Event History</h4>
            {logs.length === 0 ? (
              <p className="text-xs text-slate-400">No official logs recorded.</p>
            ) : (
              <div className="flex flex-col gap-2 mt-4 max-h-60 overflow-y-auto pr-2">
                {logs.map((log) => (
                  <div key={log.id} className="p-3 bg-slate-950/40 rounded-xl flex items-center justify-between border border-slate-900/50 text-xs">
                    <div className="flex items-center gap-3">
                      <span className={`text-[8px] font-bold px-2 py-0.5 rounded uppercase shrink-0 ${
                        log.event_type === "WARNING" || log.event_type === "PENALTY"
                          ? "bg-rose-950 text-rose-400 border border-rose-900/50" 
                          : (log.event_type === "SHIFT" 
                              ? "bg-emerald-950 text-emerald-450 border border-emerald-900/50"
                              : "bg-sky-950 text-sky-400 border border-sky-900/50")
                      }`}>
                        {log.event_type}
                      </span>
                      <span className="text-slate-300 font-medium">{log.message}</span>
                    </div>
                    <span className="text-[9px] text-slate-500 font-bold shrink-0 ml-4">
                      {new Date(log.timestamp).toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* JOB ACTIONS MODAL */}
      {showActionModal && activeJobAction && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
          <div className="w-full max-w-sm bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl">
            <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-800">
              <span className="font-bold text-slate-200 text-sm">Update Job #{activeJobAction.id}</span>
              <button onClick={() => setShowActionModal(false)} className="text-slate-400 hover:text-slate-200">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex flex-col gap-4">
              <div className="flex flex-col gap-2">
                <span className="text-[10px] uppercase font-bold text-slate-400">Standard Progression</span>
                <div className="grid grid-cols-2 gap-2">
                  <button 
                    onClick={() => handleStatusUpdate(activeJobAction.id, "En Route")}
                    className="bg-slate-850 hover:bg-slate-800 border border-slate-700/50 py-2.5 rounded-xl text-xs font-bold text-sky-400"
                  >
                    Set En Route
                  </button>
                  <button 
                    onClick={() => handleStatusUpdate(activeJobAction.id, "Arrived")}
                    className="bg-slate-850 hover:bg-slate-800 border border-slate-700/50 py-2.5 rounded-xl text-xs font-bold text-purple-400"
                  >
                    Mark Arrived
                  </button>
                </div>
                <button 
                  onClick={() => handleStatusUpdate(activeJobAction.id, "Collected")}
                  className="bg-emerald-500 hover:bg-emerald-400 text-slate-950 py-3 rounded-xl text-xs font-extrabold mt-1"
                >
                  ✅ Confirm Collected
                </button>
              </div>

              <div className="flex flex-col gap-2 mt-2 pt-2 border-t border-slate-800">
                <span className="text-[10px] uppercase font-bold text-slate-400">Log Route Delay</span>
                
                <select 
                  value={delayReason}
                  onChange={e => setDelayReason(e.target.value)}
                  className="bg-slate-950 border border-slate-850 rounded-xl px-3 py-2 text-xs focus:outline-none"
                >
                  <option value="Traffic congestion">Traffic congestion</option>
                  <option value="Vehicle breakdown">Vehicle breakdown</option>
                  <option value="Road closure">Road closure</option>
                  <option value="Severe weather">Severe weather</option>
                  <option value="Extended service duration at previous stop">Previous stop extended</option>
                </select>

                <textarea 
                  rows={2}
                  placeholder="Additional justifications notes..."
                  value={delayNotes}
                  onChange={e => setDelayNotes(e.target.value)}
                  className="bg-slate-950 border border-slate-850 rounded-xl px-3 py-2 text-xs focus:outline-none"
                />

                <button 
                  onClick={handleDelaySubmit}
                  className="bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/20 py-2 rounded-xl text-xs font-bold"
                >
                  Report Delay
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ==========================================
// 6. ADMIN PORTAL
// ==========================================
function AdminPortal({ activeTab, onNavigate }: { activeTab: string; onNavigate: (tab: string) => void }) {
  const [kpis, setKpis] = useState<any>(null);
  const [trucks, setTrucks] = useState<any[]>([]);
  const [pendingBookings, setPendingBookings] = useState<any[]>([]);
  const [complaints, setComplaints] = useState<any[]>([]);
  const [driverAnalytics, setDriverAnalytics] = useState<any[]>([]);
  const [sustainability, setSustainability] = useState<any>(null);
  
  // Policy configs
  const [threshold, setThreshold] = useState(3);
  const [penaltyHours, setPenaltyHours] = useState(1);

  // Smart Assignment recommendations states
  const [activeBookingAssign, setActiveBookingAssign] = useState<any>(null);
  const [recs, setRecs] = useState<any>(null);
  const [selectedTruckId, setSelectedTruckId] = useState<number | null>(null);

  // Complaint investigation panel states
  const [activeComplaintCheck, setActiveComplaintCheck] = useState<any>(null);
  const [isViolation, setIsViolation] = useState(true);
  const [adminNotes, setAdminNotes] = useState("");
  const [warningReason, setWarningReason] = useState("");

  // AI delay risk cache
  const [activeJobDelayCheck, setActiveJobDelayCheck] = useState<any>(null);
  const [delayRiskRes, setDelayRiskRes] = useState<any>(null);

  // AI Demand Forecast cache
  const [demandForecast, setDemandForecast] = useState<any>(null);

  // Simulated GPS runner states
  const [selectedTruckMap, setSelectedTruckMap] = useState<any>(null);
  const [mapTruckLocation, setMapTruckLocation] = useState<[number, number] | null>(null);
  const [mapInterval, setMapInterval] = useState<any>(null);
  const [mapTelemetry, setMapTelemetry] = useState<any>(null);
  const [logs, setLogs] = useState<any[]>([]);

  const refreshData = () => {
    adminService.getKPIMetrics().then(setKpis).catch(() => {});
    adminService.getLiveTrucks().then(setTrucks).catch(() => {});
    adminService.getPendingBookings().then(setPendingBookings).catch(() => {});
    adminService.getComplaints().then(setComplaints).catch(() => {});
    adminService.getDriverAnalytics().then(setDriverAnalytics).catch(() => {});
    adminService.getSustainabilityMetrics().then(setSustainability).catch(() => {});
    logsService.getLogs().then(setLogs).catch(() => {});
    adminService.getPolicyConfig().then((data) => {
      setThreshold(data.warning_threshold);
      setPenaltyHours(data.penalty_duration_hours);
    }).catch(() => {});
  };

  useEffect(() => {
    refreshData();
  }, []);

  // Poll live telemetry if a truck is being mapped
  const handleMapTruck = (truck: any) => {
    setSelectedTruckMap(truck);
    onNavigate("live_map");

    const poll = () => {
      // Tick first to advance simulated route coordinates
      simulatorService.tick(truck.id)
        .then(() => simulatorService.getStatus(truck.id))
        .then((data) => {
          setMapTruckLocation([data.latitude, data.longitude]);
          setMapTelemetry(data);
        })
        .catch(() => {});
    };

    simulatorService.control(truck.id, "play", 1.0).catch(() => {});
    poll();
    
    if (mapInterval) clearInterval(mapInterval);
    const interval = setInterval(poll, 2000);
    setMapInterval(interval);
  };

  useEffect(() => {
    return () => {
      if (mapInterval) clearInterval(mapInterval);
    };
  }, [mapInterval]);

  const handleStopMapping = () => {
    if (mapInterval) {
      clearInterval(mapInterval);
      setMapInterval(null);
    }
    if (selectedTruckMap) {
      simulatorService.control(selectedTruckMap.id, "pause").catch(() => {});
    }
    setSelectedTruckMap(null);
    setMapTruckLocation(null);
    setMapTelemetry(null);
  };

  // Policy patch
  const savePolicy = async () => {
    try {
      await adminService.updatePolicyConfig(threshold, penaltyHours);
      alert("Policy configurations updated.");
    } catch {
      alert("Error updating policy config");
    }
  };

  // AI recommendations triggers
  const triggerRecommendations = async (booking: any) => {
    setActiveBookingAssign(booking);
    try {
      const data = await adminService.getRecommendations(booking.id);
      setRecs(data);
      if (data.recommendations?.length > 0) {
        setSelectedTruckId(data.recommendations[0].truck_id);
      }
    } catch {
      alert("Error loading recommendations");
    }
  };

  // Confirm booking assignment
  const handleAssignBooking = async () => {
    if (!activeBookingAssign || !selectedTruckId) return;
    try {
      // Mock driver ID assignment (e.g. driver #1 for simplicity)
      await adminService.assignBooking(activeBookingAssign.id, selectedTruckId, 1);
      alert("Truck and driver successfully assigned.");
      setActiveBookingAssign(null);
      setRecs(null);
      refreshData();
    } catch {
      alert("Error assigning booking");
    }
  };

  // Handle complaint verification
  const handleVerifyComplaintSubmit = async () => {
    if (!activeComplaintCheck) return;
    try {
      await adminService.verifyComplaint(activeComplaintCheck.id, isViolation, adminNotes, warningReason);
      alert("Investigation logged. Notification dispatched to customer.");
      setActiveComplaintCheck(null);
      setAdminNotes("");
      setWarningReason("");
      refreshData();
    } catch {
      alert("Error submitting verification log");
    }
  };

  // AI Delay Risk evaluator trigger
  const runDelayRiskCheck = async (jobId: number) => {
    setActiveJobDelayCheck(jobId);
    try {
      const data = await adminService.getJobDelayRisk(jobId);
      setDelayRiskRes(data);
    } catch {
      alert("Error calculating delay risk");
    }
  };

  // Trigger demand forecast load
  const loadDemandForecast = async () => {
    try {
      const data = await adminService.getDemandForecast();
      setDemandForecast(data);
    } catch {
      alert("Error getting demand forecast");
    }
  };

  return (
    <div>
      {/* 6.1 KPI PANEL */}
      {activeTab === "dashboard" && (
        <div className="flex flex-col gap-8">
          {kpis && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
              <div className="glass-card rounded-2xl p-5 text-center">
                <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Active Trucks</span>
                <h3 className="text-3xl font-extrabold text-sky-400 mt-2">{kpis.active_trucks}</h3>
              </div>
              <div className="glass-card rounded-2xl p-5 text-center">
                <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Active Drivers</span>
                <h3 className="text-3xl font-extrabold text-purple-400 mt-2">{kpis.active_drivers}</h3>
              </div>
              <div className="glass-card rounded-2xl p-5 text-center">
                <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Today's Jobs</span>
                <h3 className="text-3xl font-extrabold text-emerald-400 mt-2">{kpis.today_collections}</h3>
              </div>
              <div className="glass-card rounded-2xl p-5 text-center">
                <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Warnings & Penalties</span>
                <h3 className="text-3xl font-extrabold text-rose-450 mt-2">
                  {kpis.warnings_issued} / {kpis.penalties_active}
                </h3>
              </div>
            </div>
          )}

          {/* AI Demand Prediction Trigger Panel */}
          <div className="p-6 bg-slate-900 border border-slate-800 rounded-3xl">
            <div className="flex justify-between items-center mb-4">
              <div>
                <h3 className="text-sm font-bold text-slate-200">AI Daily Demand Forecasting</h3>
                <p className="text-xs text-slate-400 mt-1">Estimate tomorrow's cleanup request load for staging vehicles.</p>
              </div>
              <button 
                onClick={loadDemandForecast}
                className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold px-4 py-2 rounded-xl text-xs"
              >
                Predict Demand Tomorrow
              </button>
            </div>
            
            {demandForecast && (
              <div className="p-4 bg-slate-950/60 rounded-2xl border border-slate-900 text-xs flex flex-col gap-2 mt-4">
                <div className="flex justify-between">
                  <span className="text-slate-400 font-medium">Tomorrow's Forecast Date</span>
                  <span className="font-bold text-slate-200">{demandForecast.date}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400 font-medium">Predicted Total Bookings</span>
                  <span className="font-bold text-sky-400">{demandForecast.total_expected_bookings}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400 font-medium">Hotspot Areas</span>
                  <span className="font-bold text-purple-400">{demandForecast.high_demand_zones?.join(", ")}</span>
                </div>
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* Live Fleet Table */}
            <div className="glass-card rounded-3xl p-6">
              <h3 className="text-sm font-bold text-slate-250 mb-4 pb-2 border-b border-slate-800">
                Live Fleet Status
              </h3>
              <div className="max-h-[300px] overflow-y-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 font-bold">
                      <th className="pb-2">Vehicle ID</th>
                      <th className="pb-2">Model</th>
                      <th className="pb-2">Status</th>
                      <th className="pb-2 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {trucks.map((t) => (
                      <tr key={t.id} className="border-b border-slate-900/60 hover:bg-slate-800/10">
                        <td className="py-2.5 font-bold text-slate-100">{t.truck_number}</td>
                        <td className="py-2.5 text-slate-400">{t.model}</td>
                        <td className="py-2.5 font-semibold">
                          <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase ${
                            t.status === "Available" ? "bg-emerald-950 text-emerald-400" : "bg-rose-950/60 text-rose-450"
                          }`}>
                            {t.status}
                          </span>
                        </td>
                        <td className="py-2.5 text-right">
                          <button 
                            onClick={() => handleMapTruck(t)}
                            className="bg-sky-500 hover:bg-sky-400 text-slate-950 text-[10px] font-bold px-2 py-1 rounded"
                          >
                            Map Track
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Policy Configuration Controls */}
            <div className="glass-card rounded-3xl p-6">
              <h3 className="text-sm font-bold text-slate-250 mb-4 pb-2 border-b border-slate-800">
                Company Policy Settings
              </h3>
              <div className="flex flex-col gap-4 text-xs">
                <div className="flex flex-col gap-1.5">
                  <label className="font-bold text-slate-400">Verified Warning Threshold</label>
                  <input 
                    type="number"
                    value={threshold}
                    onChange={e => setThreshold(parseInt(e.target.value))}
                    className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-2.5 text-slate-200"
                  />
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="font-bold text-slate-400">Shift Penalty Duration (Hours)</label>
                  <input 
                    type="number"
                    value={penaltyHours}
                    onChange={e => setPenaltyHours(parseInt(e.target.value))}
                    className="bg-slate-900 border border-slate-800 rounded-xl px-4 py-2.5 text-slate-200"
                  />
                </div>
                <button 
                  onClick={savePolicy}
                  className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold py-2.5 rounded-xl mt-2"
                >
                  Save Policy Parameters
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 6.2 FLEET MAINTENANCE TRACKER */}
      {activeTab === "maintenance" && (
        <div className="flex flex-col gap-8">
          <div className="glass-card rounded-3xl p-6">
            <h3 className="text-sm font-bold text-slate-250 mb-4 pb-2 border-b border-slate-800">
              Fleet Maintenance Tracker
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs min-w-[750px]">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 font-bold">
                    <th className="pb-2">Vehicle ID</th>
                    <th className="pb-2">Model</th>
                    <th className="pb-2">Telemetry</th>
                    <th className="pb-2">Maintenance</th>
                    <th className="pb-2">Last Service</th>
                    <th className="pb-2">Next Service</th>
                    <th className="pb-2 text-right">Mileage</th>
                    <th className="pb-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {trucks.map((t) => (
                    <tr key={t.id} className="border-b border-slate-900/60 hover:bg-slate-800/10">
                      <td className="py-2.5 font-bold text-slate-100">{t.truck_number}</td>
                      <td className="py-2.5 text-slate-400">{t.model}</td>
                      <td className="py-2.5 font-semibold">
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase ${
                          t.status === "Available" ? "bg-emerald-950 text-emerald-400" : "bg-rose-950/60 text-rose-450"
                        }`}>
                          {t.status}
                        </span>
                      </td>
                      <td className="py-2.5 font-semibold">
                        {t.maintenance_status === "Good" ? (
                          <span className="bg-emerald-950/80 text-emerald-400 border border-emerald-800/40 rounded-full px-2.5 py-0.5 text-[10px] font-bold inline-flex items-center gap-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                            Good
                          </span>
                        ) : t.maintenance_status === "Service Due" ? (
                          <span className="bg-amber-950/80 text-amber-400 border border-amber-800/40 rounded-full px-2.5 py-0.5 text-[10px] font-bold inline-flex items-center gap-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-amber-450 animate-pulse"></span>
                            Service Due
                          </span>
                        ) : t.maintenance_status === "Maintenance Required" ? (
                          <span className="bg-rose-950/80 text-rose-400 border border-rose-800/40 rounded-full px-2.5 py-0.5 text-[10px] font-bold inline-flex items-center gap-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-rose-500 animate-ping"></span>
                            Maint. Required
                          </span>
                        ) : (
                          <span className="bg-emerald-950/80 text-emerald-400 border border-emerald-800/40 rounded-full px-2.5 py-0.5 text-[10px] font-bold inline-flex items-center gap-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                            Good
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 text-slate-400 font-medium">{t.last_service || "N/A"}</td>
                      <td className="py-2.5 text-slate-400 font-medium">{t.next_service || "N/A"}</td>
                      <td className="py-2.5 text-right font-bold text-slate-300">{t.mileage ? `${t.mileage.toLocaleString()} km` : "0 km"}</td>
                      <td className="py-2.5 text-right">
                        <button 
                          onClick={() => handleMapTruck(t)}
                          className="bg-sky-500 hover:bg-sky-400 text-slate-950 text-[10px] font-bold px-2 py-1 rounded"
                        >
                          Map Track
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* 6.3 LIVE TELEMETRY MAP */}
      {activeTab === "live_map" && (
        <div className="flex flex-col gap-4">
          <div className="flex items-center justify-between bg-slate-900 p-4 border border-slate-800 rounded-2xl text-xs">
            <div>
              <h3 className="text-sm font-bold text-slate-100">GIS Operations Fleet Control</h3>
              <p className="text-slate-400 mt-1">
                {selectedTruckMap ? `Tracking ${selectedTruckMap.truck_number} | Speed: ${mapTelemetry?.speed || 0} km/h` : "Select a vehicle to watch live movement"}
              </p>
            </div>
            {selectedTruckMap && (
              <button 
                onClick={handleStopMapping}
                className="bg-rose-500/15 hover:bg-rose-500/30 text-rose-450 border border-rose-500/20 px-3 py-1.5 rounded-xl font-bold"
              >
                Exits Live Map
              </button>
            )}
          </div>

          <div className="h-[500px] w-full rounded-3xl overflow-hidden border border-slate-800">
            {mapTruckLocation ? (
              <MapContainer 
                center={mapTruckLocation} 
                zoom={13} 
                style={{ height: "100%", width: "100%" }}
              >
                <TileLayer
                  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                />
                <Marker position={mapTruckLocation} icon={truckMarkerIcon}>
                  <Popup>
                    <div className="text-slate-900 font-semibold text-xs">
                      🚛 Vehicle: {selectedTruckMap?.truck_number}<br />
                      Status: {mapTelemetry?.status}
                    </div>
                  </Popup>
                </Marker>
                {/* Depot coordinates */}
                <Marker position={[13.0827, 80.2707]} icon={depotMarkerIcon}>
                  <Popup>Main Operations Depot</Popup>
                </Marker>
                <MapRecenter center={mapTruckLocation} />
              </MapContainer>
            ) : (
              <div className="w-full h-full bg-slate-950 flex flex-col items-center justify-center gap-2">
                <MapPin className="w-8 h-8 text-slate-700 animate-bounce" />
                <span className="text-xs text-slate-400">No active tracking target. Select a vehicle from Dashboard to display.</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* 6.3 ON-DEMAND CLEANUPS PANEL */}
      {activeTab === "bookings" && (
        <div className="glass-card rounded-3xl p-6">
          <h3 className="text-sm font-bold text-slate-200 mb-4 pb-2 border-b border-slate-800">
            On-Demand Cleanup Requests
          </h3>
          
          {pendingBookings.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">No new cleanup requests awaiting dispatch.</p>
          ) : (
            <div className="flex flex-col gap-4">
              {pendingBookings.map((b) => (
                <div key={b.id} className="p-4 bg-slate-950/40 border border-slate-900 rounded-2xl flex items-center justify-between">
                  <div>
                    <span className="font-bold text-xs text-slate-350">{b.service_type} Cleanup</span>
                    <span className="text-[10px] text-slate-500 block mt-1.5">
                      Location: {b.address} | Waste Weight: {b.estimated_waste_weight_kg} kg
                    </span>
                  </div>
                  <button 
                    onClick={() => triggerRecommendations(b)}
                    className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold px-3.5 py-2 rounded-xl text-xs shadow"
                  >
                    Investigate Recommendations
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* AI recommendations dialog */}
          {recs && activeBookingAssign && (
            <div className="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
              <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl">
                <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-800">
                  <span className="font-bold text-slate-200 text-sm">Smart Dispatch Allocator</span>
                  <button onClick={() => setRecs(null)} className="text-slate-400 hover:text-slate-200">
                    <X className="w-5 h-5" />
                  </button>
                </div>

                <div className="flex flex-col gap-4 text-xs">
                  {/* AI select prompt */}
                  {recs.ai_selection && (
                    <div className="p-3 bg-purple-950/30 border border-purple-800/30 rounded-xl flex gap-3">
                      <Sparkles className="w-5 h-5 text-purple-400 shrink-0" />
                      <div>
                        <span className="font-bold text-purple-300 block">AI Recommended Selection</span>
                        <p className="text-purple-300 mt-1 leading-normal">{recs.ai_selection.reason}</p>
                      </div>
                    </div>
                  )}

                  <span className="font-bold text-slate-400">Available Vehicles</span>
                  <div className="flex flex-col gap-2 max-h-48 overflow-y-auto">
                    {recs.recommendations?.map((r: any) => (
                      <div 
                        key={r.truck_id}
                        onClick={() => setSelectedTruckId(r.truck_id)}
                        className={`p-3 rounded-xl border flex items-center justify-between cursor-pointer ${
                          selectedTruckId === r.truck_id ? "bg-sky-950/20 border-sky-400" : "bg-slate-950/30 border-slate-850"
                        }`}
                      >
                        <div>
                          <span className="font-bold text-slate-300 block">{r.truck_number} ({r.vehicle_type})</span>
                          <span className="text-[10px] text-slate-500">Distance: {r.distance_km} km | ETA: {r.eta_minutes} mins</span>
                        </div>
                        <span className="text-slate-300 font-bold">₹{activeBookingAssign.total_price}</span>
                      </div>
                    ))}
                  </div>

                  <button 
                    onClick={handleAssignBooking}
                    className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold py-3 rounded-xl mt-2 text-xs"
                  >
                    Confirm Assign Dispatch
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 6.4 COMPLAINTS INVESTIGATOR */}
      {activeTab === "complaints" && (
        <div className="glass-card rounded-3xl p-6">
          <h3 className="text-sm font-bold text-slate-200 mb-4 pb-2 border-b border-slate-800">
            Complaint Investigation Queue
          </h3>
          {complaints.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">No complaints filed by customers.</p>
          ) : (
            <div className="flex flex-col gap-4">
              {complaints.map((c) => (
                <div key={c.id} className="p-4 bg-slate-950/40 border border-slate-900 rounded-2xl flex items-center justify-between">
                  <div>
                    <div className="flex items-center gap-3">
                      <span className="font-bold text-xs text-slate-350">{c.category}</span>
                      <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full uppercase ${
                        c.status === "Verified" ? "bg-rose-950 text-rose-400" : "bg-sky-950 text-sky-400"
                      }`}>
                        {c.status}
                      </span>
                    </div>
                    <span className="text-[10px] text-slate-400 block mt-2 leading-normal">
                      Description: {c.description}
                    </span>
                  </div>
                  
                  {c.status === "Submitted" && (
                    <button
                      onClick={() => {
                        setActiveComplaintCheck(c);
                        setIsViolation(true);
                      }}
                      className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold px-3 py-1.5 rounded-xl text-xs shadow-md shrink-0"
                    >
                      Investigate Ticket
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Investigation modal */}
          {activeComplaintCheck && (
            <div className="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
              <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl">
                <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-800">
                  <span className="font-bold text-slate-200 text-sm">Verify Complaint Ticket #{activeComplaintCheck.id}</span>
                  <button onClick={() => setActiveComplaintCheck(null)} className="text-slate-400 hover:text-slate-200">
                    <X className="w-5 h-5" />
                  </button>
                </div>

                <div className="flex flex-col gap-4 text-xs">
                  {/* Detailed metrics box */}
                  <div className="p-3.5 bg-slate-950 rounded-xl border border-slate-850 flex flex-col gap-2">
                    <div className="flex justify-between">
                      <span className="text-slate-400">Customer Category:</span>
                      <span className="font-bold text-slate-200">{activeComplaintCheck.category}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Reason reported by driver:</span>
                      <span className="font-bold text-rose-400">
                        {activeComplaintCheck.job?.delay_reason || "No delay reason filed by driver"}
                      </span>
                    </div>
                  </div>

                  <div className="flex flex-col gap-1">
                    <label className="font-bold text-slate-400">Verifying Judgment</label>
                    <select 
                      value={isViolation ? "true" : "false"}
                      onChange={e => setIsViolation(e.target.value === "true")}
                      className="bg-slate-950 border border-slate-850 rounded-xl px-4 py-2.5 focus:outline-none"
                    >
                      <option value="true">⚠️ Violation Confirmed (Issue Warning to Driver)</option>
                      <option value="false">✅ Justified Delay (Reject Complaint Ticket)</option>
                    </select>
                  </div>

                  {isViolation && (
                    <div className="flex flex-col gap-1">
                      <label className="font-bold text-slate-400">Warning Reason Log</label>
                      <input 
                        type="text" 
                        placeholder="e.g. Unjustified delay or missed collection stops"
                        value={warningReason}
                        onChange={e => setWarningReason(e.target.value)}
                        className="bg-slate-950 border border-slate-850 rounded-xl px-4 py-2.5 focus:outline-none"
                      />
                    </div>
                  )}

                  <div className="flex flex-col gap-1">
                    <label className="font-bold text-slate-400">Investigation Comments (Admin Notes)</label>
                    <textarea 
                      rows={3}
                      required
                      placeholder="Administrative notes explaining verdict decisions..."
                      value={adminNotes}
                      onChange={e => setAdminNotes(e.target.value)}
                      className="bg-slate-950 border border-slate-850 rounded-xl px-4 py-2.5 focus:outline-none"
                    />
                  </div>

                  <button 
                    onClick={handleVerifyComplaintSubmit}
                    className="bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold py-3 rounded-xl mt-2 text-xs"
                  >
                    Submit Verification Decision
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 6.5 FLEET RANKINGS / ANALYTICS */}
      {activeTab === "analytics" && (
        <div className="flex flex-col gap-6">
          <div className="glass-card rounded-3xl p-6">
            <h3 className="text-sm font-bold text-slate-200 mb-6 pb-2 border-b border-slate-800">
              Driver Performance Leaderboard
            </h3>
            
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 font-bold">
                    <th className="pb-2">Driver Name</th>
                    <th className="pb-2">Jobs Done</th>
                    <th className="pb-2">On-Time Rate</th>
                    <th className="pb-2">Warnings</th>
                    <th className="pb-2">Penalties</th>
                    <th className="pb-2">Avg Rating</th>
                    <th className="pb-2 text-right">Route Risk Evaluator</th>
                  </tr>
                </thead>
                <tbody>
                  {driverAnalytics.map((row) => (
                    <tr key={row.driver_id} className="border-b border-slate-900/60 hover:bg-slate-800/10">
                      <td className="py-3 font-semibold text-slate-200">{row.name}</td>
                      <td className="py-3 text-slate-400">{row.jobs_completed}</td>
                      <td className="py-3 font-semibold text-slate-350">{row.on_time_rate}%</td>
                      <td className="py-3">
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                          row.warnings_count >= 2 ? "bg-rose-950 text-rose-450" : "bg-slate-950 text-slate-400"
                        }`}>
                          {row.warnings_count}
                        </span>
                      </td>
                      <td className="py-3">
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                          row.penalties_count > 0 ? "bg-rose-900 text-rose-300" : "bg-slate-950 text-slate-400"
                        }`}>
                          {row.penalties_count} active
                        </span>
                      </td>
                      <td className="py-3 text-amber-400 font-bold">⭐ {row.rating}</td>
                      <td className="py-3 text-right">
                        <button 
                          onClick={() => runDelayRiskCheck(row.driver_id)}
                          className="bg-purple-500 hover:bg-purple-400 text-slate-950 text-[10px] font-bold px-2 py-1 rounded shadow"
                        >
                          Check Delay Risk
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Dynamic AI Risk Evaluator Result Dialog */}
          {delayRiskRes && activeJobDelayCheck && (
            <div className="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
              <div className="w-full max-w-sm bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl">
                <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-800">
                  <span className="font-bold text-slate-200 text-sm">AI Delay Risk Predictor</span>
                  <button onClick={() => setDelayRiskRes(null)} className="text-slate-400 hover:text-slate-200">
                    <X className="w-5 h-5" />
                  </button>
                </div>

                <div className="flex flex-col gap-4 text-xs">
                  <div className="p-4 bg-slate-950 rounded-2xl border border-slate-850 flex flex-col items-center gap-2">
                    <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Delay Risk Index</span>
                    <h3 className={`text-4xl font-black ${
                      delayRiskRes.prediction.risk_level === "High" ? "text-rose-400" : "text-sky-400"
                    }`}>
                      {delayRiskRes.prediction.delay_risk_percentage}%
                    </h3>
                    <span className="text-[10px] uppercase font-bold text-slate-400">
                      Level: {delayRiskRes.prediction.risk_level}
                    </span>
                  </div>

                  <div className="flex flex-col gap-2">
                    <span className="font-bold text-slate-400">Evaluated Parameters</span>
                    <div className="p-3 bg-slate-950/50 rounded-xl flex flex-col gap-1.5 text-slate-350 border border-slate-900">
                      <div className="flex justify-between">
                        <span>Coverage Distance</span>
                        <span>{delayRiskRes.parameters.distance_km} km</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Traffic Factor Index</span>
                        <span>{delayRiskRes.parameters.traffic_factor} / 5</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Driver On-Time Ratio</span>
                        <span>{delayRiskRes.parameters.driver_on_time_pct}%</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Active Stops</span>
                        <span>{delayRiskRes.parameters.num_stops} stop(s)</span>
                      </div>
                    </div>
                  </div>

                  <div className="p-3 bg-sky-950/20 border border-sky-800/20 rounded-xl text-xs flex gap-2">
                    <Clock className="w-5 h-5 text-sky-400 shrink-0" />
                    <p className="text-sky-300 leading-normal">
                      <strong>AI Explanation:</strong> {delayRiskRes.prediction.reasons}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 6.6 SUSTAINABILITY REPORT */}
      {activeTab === "sustainability" && sustainability && (
        <div className="flex flex-col gap-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="glass-card rounded-2xl p-6 text-center flex flex-col items-center justify-center">
              <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Distance Optimized</span>
              <h3 className="text-3xl font-extrabold text-sky-400 mt-2">{sustainability.distance_reduced_km} km</h3>
              <p className="text-[10px] text-slate-400 mt-1">Estimate route miles saved</p>
            </div>
            <div className="glass-card rounded-2xl p-6 text-center flex flex-col items-center justify-center">
              <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Estimated Fuel Saved</span>
              <h3 className="text-3xl font-extrabold text-purple-400 mt-2">{sustainability.fuel_saved_liters} Liters</h3>
              <p className="text-[10px] text-slate-400 mt-1">Liters of diesel offset</p>
            </div>
            <div className="glass-card rounded-2xl p-6 text-center flex flex-col items-center justify-center">
              <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">CO₂ Emitted Offsets</span>
              <h3 className="text-3xl font-extrabold text-emerald-400 mt-2">{sustainability.co2_reduction_kg} kg</h3>
              <p className="text-[10px] text-slate-400 mt-1">Estimated greenhouse offset</p>
            </div>
          </div>

          <div className="p-6 bg-slate-900 border border-slate-800 rounded-3xl">
            <h3 className="text-sm font-bold text-slate-200 mb-4 flex items-center gap-2">
              <Leaf className="w-5 h-5 text-emerald-400" />
              <span>Sustainability Performance Analytics</span>
            </h3>
            
            <div className="p-4 bg-slate-950/60 rounded-2xl border border-slate-900 text-xs flex flex-col gap-3">
              <div className="flex justify-between">
                <span className="text-slate-400">Routing Fuel Efficiency Index</span>
                <span className="font-bold text-slate-200">{sustainability.collection_efficiency_pct}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Total Fleet Utility Ratio</span>
                <span className="font-bold text-slate-200">{sustainability.truck_utilization_pct}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">On-Time Crew Collection Percentage</span>
                <span className="font-bold text-slate-200">{sustainability.on_time_collection_pct}%</span>
              </div>
            </div>
            <span className="text-[9px] text-slate-500 block mt-4 text-center">
              🌱 Simulation / Prototype Estimates. Values are modeled dynamically based on route length reductions.
            </span>
          </div>
        </div>
      )}

      {/* 6.7 GLOBAL SYSTEM EVENT AUDIT LOGS */}
      {activeTab === "audit_logs" && (
        <div className="glass-card rounded-3xl p-6 md:p-8 max-w-4xl mx-auto">
          <div className="flex items-center gap-3 mb-6 pb-4 border-b border-slate-800">
            <Clock className="w-6 h-6 text-sky-400" />
            <div>
              <h3 className="text-sm font-bold text-slate-100">Global Operations Audit Log</h3>
              <p className="text-xs text-slate-400 mt-0.5">Chronological system log auditing orders, shift actions, warnings, and route assignments.</p>
            </div>
          </div>
          
          {logs.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">No system events logged in database.</p>
          ) : (
            <div className="flex flex-col gap-2 max-h-[500px] overflow-y-auto pr-2">
              {logs.map((log) => (
                <div key={log.id} className="p-3 bg-slate-950/40 border border-slate-900/60 rounded-xl flex items-center justify-between text-xs">
                  <div className="flex items-center gap-3">
                    <span className={`text-[8px] font-bold px-2 py-0.5 rounded uppercase shrink-0 ${
                      log.event_type === "ORDER" 
                        ? "bg-sky-950 text-sky-400 border border-sky-900/50" 
                        : (log.event_type === "WARNING" || log.event_type === "PENALTY" 
                            ? "bg-rose-950 text-rose-400 border border-rose-900/50"
                            : (log.event_type === "SHIFT" 
                                ? "bg-emerald-950 text-emerald-400 border border-emerald-900/50"
                                : "bg-purple-950 text-purple-400 border border-purple-900/50"))
                    }`}>
                      {log.event_type}
                    </span>
                    <span className="text-slate-350">{log.message}</span>
                  </div>
                  <span className="text-[10px] text-slate-500 font-bold shrink-0 ml-4">
                    {new Date(log.timestamp).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
