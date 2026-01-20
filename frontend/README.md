# Alumni Tracking System - Frontend

Modern React TypeScript dashboard for the Alumni Tracking System, providing an intuitive interface for alumni management, web mining analytics, and administrative functions.

## 🚀 Features

- **Modern UI**: Built with React 18 and TypeScript for type safety
- **Material Design**: Professional Material-UI components
- **Responsive Design**: Mobile-first approach with adaptive layouts
- **Real-time Updates**: Socket.io integration for live notifications
- **Data Visualization**: Interactive charts with Recharts
- **Form Management**: React Hook Form with validation
- **State Management**: React Query for efficient API state management

## 📋 Prerequisites

- **Node.js 18+**
- **npm or yarn**
- **Backend API** running (see [backend setup](../backend/README.md))

## 🛠️ Installation

### 1. Clone and Setup
```bash
git clone https://github.com/yourusername/tracking_alumni_and_web_mining.git
cd tracking_alumni_and_web_mining/frontend
```

### 2. Install Dependencies
```bash
npm install
```

### 3. Environment Configuration

The frontend uses Vite for build tooling. Create `.env.local` for local development:

```env
# Backend API URL
VITE_API_BASE_URL=http://localhost:8000/api/v1

# Socket.io server URL
VITE_SOCKET_URL=http://localhost:8000

# Application settings
VITE_APP_NAME=Alumni Tracking System
VITE_APP_VERSION=1.0.0
```

## 🚀 Development

### Start Development Server
```bash
npm run dev
```

The development server will start at `http://localhost:5173` with hot reload enabled.

### Build for Production
```bash
npm run build
```

This creates an optimized production build in the `dist/` directory.

### Preview Production Build
```bash
npm run preview
```

## 🏗️ Project Structure

```
frontend/
├── public/                  # Static assets
│   └── vite.svg
├── src/
│   ├── components/          # Reusable UI components
│   │   ├── Alumni/          # Alumni-specific components
│   │   ├── Auth/            # Authentication components
│   │   ├── Layout/          # Layout and navigation
│   │   ├── Notifications/   # Toast notifications
│   │   ├── RealTime/        # Real-time components
│   │   └── WebMining/       # Mining dashboard components
│   ├── contexts/            # React contexts
│   │   ├── AuthContext.tsx  # Authentication state
│   │   └── SocketContext.tsx # WebSocket connections
│   ├── hooks/               # Custom React hooks
│   │   ├── useAlumni.ts     # Alumni data hooks
│   │   └── useAlumniMining.ts # Mining hooks
│   ├── pages/               # Page components
│   │   ├── Admin/           # Admin dashboard
│   │   ├── Alumni/          # Alumni management
│   │   ├── Auth/            # Login/register
│   │   ├── Dashboard/       # Main dashboard
│   │   └── WebMining/       # Mining analytics
│   ├── services/            # API service functions
│   │   ├── alumniService.ts
│   │   ├── authService.ts
│   │   └── webMiningService.ts
│   ├── types/               # TypeScript type definitions
│   ├── utils/               # Utility functions
│   ├── App.tsx              # Main application component
│   ├── main.tsx             # Application entry point
│   └── vite-env.d.ts        # Vite type definitions
├── package.json
├── tsconfig.json
├── vite.config.ts
└── README.md
```

## 🎨 UI Components

### Key Components

- **Dashboard**: Overview with statistics and recent activities
- **AlumniTable**: Data table with sorting, filtering, and pagination
- **MiningCharts**: Interactive charts for mining analytics
- **AuthForm**: Login/register forms with validation
- **NotificationSystem**: Toast notifications for user feedback

### Design System

- **Material-UI Theme**: Consistent color scheme and typography
- **Responsive Grid**: Adaptive layouts for all screen sizes
- **Dark/Light Mode**: Theme switching capability (future feature)

## 🔧 Configuration

### Vite Configuration (`vite.config.ts`)
```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
```

### TypeScript Configuration (`tsconfig.json`)
```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

## 🌐 API Integration

### Service Layer
API calls are abstracted into service modules:

```typescript
// services/alumniService.ts
export const getAlumni = async (params: AlumniQueryParams) => {
  const response = await apiClient.get('/alumni', { params });
  return response.data;
};
```

### React Query Integration
```typescript
// hooks/useAlumni.ts
export const useAlumni = (params: AlumniQueryParams) => {
  return useQuery({
    queryKey: ['alumni', params],
    queryFn: () => alumniService.getAlumni(params),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};
```

## 🔐 Authentication

### JWT Token Management
- Tokens stored in localStorage
- Automatic token refresh
- Protected route guards

### Auth Context
```typescript
const AuthContext = createContext<AuthContextType>({
  user: null,
  login: async () => {},
  logout: () => {},
  isAuthenticated: false,
});
```

## 📊 Data Visualization

### Charts Library
Uses Recharts for interactive data visualization:

```typescript
import { LineChart, Line, XAxis, YAxis, ResponsiveContainer } from 'recharts';

const MiningChart = ({ data }) => (
  <ResponsiveContainer width="100%" height={300}>
    <LineChart data={data}>
      <XAxis dataKey="date" />
      <YAxis />
      <Line type="monotone" dataKey="success" stroke="#8884d8" />
    </LineChart>
  </ResponsiveContainer>
);
```

## 🧪 Testing

### Unit Tests
```bash
npm run test
```

### E2E Tests (Future)
```bash
npm run test:e2e
```

## 🚀 Deployment

### Build Optimization
```bash
# Production build
npm run build

# Analyze bundle size
npm run build -- --mode analyze
```

### Static Deployment
The `dist/` folder contains static files ready for deployment to:
- Netlify
- Vercel
- GitHub Pages
- Apache/Nginx

### Environment Variables for Production
```env
VITE_API_BASE_URL=https://your-api-domain.com/api/v1
VITE_SOCKET_URL=https://your-api-domain.com
```

## 🔧 Development Scripts

```json
{
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "lint": "eslint src --ext ts,tsx --report-unused-disable-directives --max-warnings 0",
    "format": "prettier --write src/**/*.{ts,tsx}",
    "type-check": "tsc --noEmit"
  }
}
```

## 🐛 Troubleshooting

### Common Issues

**Build Errors**
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install
```

**Type Errors**
```bash
# Check TypeScript compilation
npm run type-check
```

**API Connection Issues**
- Verify backend is running on correct port
- Check CORS configuration
- Review network/firewall settings

**Hot Reload Not Working**
```bash
# Restart dev server
npm run dev
```

## 📱 Mobile Responsiveness

The application is designed mobile-first with:
- Responsive grid layouts
- Touch-friendly interactions
- Optimized typography scaling
- Collapsible navigation

## 🌟 Future Enhancements

- [ ] Dark/light theme toggle
- [ ] PWA capabilities
- [ ] Offline support
- [ ] Advanced data export features
- [ ] Real-time collaboration
- [ ] Mobile app (React Native)

## 📞 Support

- Check the main project README for overall documentation
- Review component documentation in code comments
- Create GitHub issues for bugs/features
```
- Opens at: `http://localhost:5173`
- Hot reload enabled for instant updates

### Build for Production
```bash
npm run build
```
- Optimized build created in `dist/` folder
- Ready for deployment

### Preview Production Build
```bash
npm run preview
```

## 🏗️ Project Structure

```
src/
├── components/           # Reusable UI components
│   ├── Auth/            # Authentication components
│   └── Layout/          # Layout and navigation components
├── contexts/            # React Context providers
│   └── AuthContext.tsx  # Authentication state management
├── pages/               # Main application pages
│   ├── Auth/           # Login and authentication pages
│   ├── Dashboard/      # Main dashboard overview
│   ├── Alumni/         # Alumni management interface
│   ├── Fleet/          # Fleet tracking and maps
│   └── WebMining/      # Web mining analytics
├── App.tsx             # Main application component
└── main.tsx           # Application entry point
```

## 🔐 Authentication

### Demo Credentials
For development and testing purposes:
- **Email**: `admin@example.com`
- **Password**: `password123`

### Authentication Flow
1. User enters credentials on login page
2. JWT token received from backend API
3. Token stored in localStorage for persistence
4. All API requests include Authorization header
5. Protected routes check authentication status

## 🎨 UI Components

### Navigation Structure
- **Dashboard**: System overview and statistics
- **Alumni Management**: Alumni profiles and data
- **Fleet Tracking**: Real-time vehicle tracking
- **Web Mining**: Data collection analytics

### Responsive Design
- Mobile-first approach with Material-UI
- Collapsible sidebar navigation
- Responsive grid layouts
- Touch-friendly interface elements

## 🔌 API Integration

### Backend Connection
- Base URL: `http://localhost:8000`
- Authentication: JWT Bearer tokens
- Request/Response: JSON format

### Supported APIs
- **Authentication**: Login/logout
- **Alumni Management**: CRUD operations
- **Fleet Tracking**: GPS data and routes
- **Web Mining**: Analytics and reports

## 🧪 Development Workflow

### Code Quality
- **TypeScript** for type safety
- **ESLint** for code linting
- **Strict mode** enabled
- **Component isolation** for maintainability

### Development Tools
- **VS Code Extensions**: React, TypeScript support
- **Hot Reload**: Instant code updates
- **Error Overlay**: Clear error reporting
- **DevTools**: React and Redux DevTools compatible

## 📱 Features Overview

### Dashboard Page
- System statistics overview
- Quick action buttons
- Recent activity feed
- Performance metrics

### Alumni Management
- Alumni profile listing
- Search and filter capabilities
- CRUD operations
- Import/export functionality

### Fleet Tracking
- Interactive map interface
- Real-time vehicle positions
- Route history and analytics
- Geofencing capabilities

### Web Mining
- Data collection monitoring
- Social media analytics
- Search operation management
- Platform performance tracking

## 🔧 Configuration

### TypeScript Configuration
- Strict mode enabled
- Modern ES2022 target
- React JSX transform
- Module bundler resolution

### Build Configuration
- Vite bundler with optimizations
- Code splitting for performance
- Asset optimization
- Production-ready builds

## 🚀 Deployment

### Production Build
```bash
npm run build
```

### Deployment Options
- **Static hosting**: Netlify, Vercel, GitHub Pages
- **CDN deployment**: CloudFront, CloudFlare
- **Server deployment**: Nginx, Apache
- **Container deployment**: Docker

### Environment Variables
- `VITE_API_BASE_URL`: Backend API URL (default: http://localhost:8000)
- `VITE_APP_NAME`: Application name

## 🛡️ Security

- JWT token authentication
- Protected route enforcement
- Secure API communication
- Input validation and sanitization
- XSS protection via React

## 📈 Performance

- **Bundle Analysis**: Optimized chunk splitting
- **Code Splitting**: Dynamic imports for routes
- **Caching**: React Query for API state
- **Lazy Loading**: Components and routes
- **Asset Optimization**: Minification and compression

## 🐛 Troubleshooting

### Common Issues

1. **Module not found errors**:
   - TypeScript language server may show false errors
   - Build process works correctly despite warnings
   - Restart VS Code TypeScript server if needed

2. **Development server not starting**:
   - Check port 5173 availability
   - Clear npm cache: `npm cache clean --force`
   - Delete node_modules and reinstall

3. **Build failures**:
   - Check TypeScript errors in terminal
   - Ensure all imports are correct
   - Verify dependency versions

### Performance Issues
- Large bundle size warning is expected
- Consider code splitting for production
- Monitor with React DevTools Profiler

## 🤝 Contributing

1. Follow TypeScript best practices
2. Use Material-UI components consistently
3. Maintain responsive design principles
4. Write descriptive commit messages
5. Test authentication flows thoroughly

## 📄 License

This project is part of the Alumni Tracking System educational project.

## 🔗 Related Projects

- **Backend API**: Alumni Tracking System FastAPI backend
- **Mobile App**: Flutter mobile application (planned)
- **IoT Integration**: GPS tracking hardware (planned)

---

For questions or issues, please refer to the main project documentation or contact the development team.