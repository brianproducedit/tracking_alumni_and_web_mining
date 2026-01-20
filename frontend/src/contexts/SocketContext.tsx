import React, { createContext, useContext, useState } from 'react';
import type { ReactNode } from 'react';

// Types for real-time events
export interface RealTimeNotification {
  id: string;
  type: 'alumni' | 'fleet' | 'mining' | 'event' | 'system';
  title: string;
  message: string;
  timestamp: Date;
  priority: 'low' | 'medium' | 'high' | 'critical';
  data?: any;
}

export interface FleetUpdate {
  vehicleId: string;
  position: [number, number];
  speed: number;
  status: 'active' | 'idle' | 'offline' | 'maintenance';
  batteryLevel: number;
  timestamp: Date;
}

export interface MiningProgress {
  alumniId: string;
  alumniName?: string;
  status: 'initiated' | 'in-progress' | 'completed' | 'failed';
  progress: number; // 0-100
  currentSource?: string;
  completedSources: string[];
  totalSources: number;
  resultsFound: number;
  estimatedCompletion?: string;
  startedAt: Date;
  completedAt?: Date;
  error?: string;
}

// Socket context interface (simplified without Socket.IO)
interface SocketContextType {
  socket: null;
  connected: boolean;
  notifications: RealTimeNotification[];
  fleetUpdates: FleetUpdate[];
  miningProgress: MiningProgress[];
  addNotification: (notification: Omit<RealTimeNotification, 'id' | 'timestamp'>) => void;
  markNotificationRead: (id: string) => void;
  clearNotifications: () => void;
  updateMiningProgress: (progress: MiningProgress) => void;
  removeMiningProgress: (alumniId: string) => void;
  getMiningProgress: (alumniId: string) => MiningProgress | undefined;
  subscribe: (event: string, callback: (data: any) => void) => void;
  unsubscribe: (event: string) => void;
}

interface SocketProviderProps {
  children: ReactNode;
}

// Context
const SocketContext = createContext<SocketContextType | undefined>(undefined);

export const SocketProvider: React.FC<SocketProviderProps> = ({ children }) => {
  const [notifications, setNotifications] = useState<RealTimeNotification[]>([]);
  const [fleetUpdates] = useState<FleetUpdate[]>([]);
  const [miningProgress, setMiningProgress] = useState<MiningProgress[]>([]);

  const addNotification = (notification: Omit<RealTimeNotification, 'id' | 'timestamp'>) => {
    const newNotification: RealTimeNotification = {
      ...notification,
      id: Date.now().toString(),
      timestamp: new Date(),
    };
    setNotifications(prev => [newNotification, ...prev.slice(0, 49)]);
  };

  const markNotificationRead = (id: string) => {
    setNotifications(prev => prev.filter(notification => notification.id !== id));
  };

  const clearNotifications = () => {
    setNotifications([]);
  };

  const updateMiningProgress = (progress: MiningProgress) => {
    setMiningProgress(prev => {
      const existing = prev.findIndex(p => p.alumniId === progress.alumniId);
      if (existing >= 0) {
        const updated = [...prev];
        updated[existing] = progress;
        return updated;
      } else {
        return [...prev, progress];
      }
    });
  };

  const removeMiningProgress = (alumniId: string) => {
    setMiningProgress(prev => prev.filter(p => p.alumniId !== alumniId));
  };

  const getMiningProgress = (alumniId: string): MiningProgress | undefined => {
    return miningProgress.find(p => p.alumniId === alumniId);
  };

  const subscribe = () => {
    console.log('Socket.IO subscribe temporarily disabled');
  };

  const unsubscribe = () => {
    console.log('Socket.IO unsubscribe temporarily disabled');
  };

  const value: SocketContextType = {
    socket: null,
    connected: false,
    notifications,
    fleetUpdates,
    miningProgress,
    addNotification,
    markNotificationRead,
    clearNotifications,
    updateMiningProgress,
    removeMiningProgress,
    getMiningProgress,
    subscribe,
    unsubscribe,
  };

  return <SocketContext.Provider value={value}>{children}</SocketContext.Provider>;
};

// Hook to use socket context
export const useSocket = (): SocketContextType => {
  const context = useContext(SocketContext);
  if (context === undefined) {
    throw new Error('useSocket must be used within a SocketProvider');
  }
  return context;
};

export default SocketContext;