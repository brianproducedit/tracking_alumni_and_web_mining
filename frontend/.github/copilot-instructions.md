# Alumni Tracking System - React Dashboard

## Project Overview
This is a comprehensive React TypeScript dashboard for the Alumni Tracking System, providing administrative interfaces for:
- Alumni management and profiles
- Real-time fleet GPS tracking and visualization
- Web mining analytics and social media data collection
- System administration and user management

## Technology Stack
- **Frontend**: React 18 + TypeScript + Vite
- **UI Framework**: Material-UI (MUI) with responsive design
- **Routing**: React Router with protected routes
- **State Management**: React Query for API state + React Context for auth
- **Real-time**: Socket.io client for live updates
- **Maps**: Leaflet integration for fleet tracking visualization
- **Authentication**: JWT-based with token persistence

## Development Environment
- **Build Tool**: Vite for fast development and optimized builds
- **Development Server**: http://localhost:5173
- **Backend API**: http://localhost:8000 (FastAPI server)
- **Code Quality**: TypeScript strict mode, ESLint configuration

## Key Features Implemented
- ✅ Authentication system with JWT tokens
- ✅ Responsive layout with collapsible sidebar navigation
- ✅ Protected routing and route guards
- ✅ Dashboard overview with statistics
- ✅ Alumni management interface (placeholder)
- ✅ Fleet tracking page (placeholder)
- ✅ Web mining analytics page (placeholder)
- ✅ Professional Material-UI components

## Development Guidelines
- Follow TypeScript best practices with strict typing
- Use Material-UI components consistently for UI consistency
- Maintain responsive design principles for mobile compatibility
- Implement proper error handling and loading states
- Write descriptive component names and maintain clear file structure
- Test authentication flows and protected routes thoroughly

## API Integration
- Base URL: http://localhost:8000
- Authentication: JWT Bearer tokens in Authorization headers
- Request/Response format: JSON
- Supported endpoints: Auth, Alumni CRUD, Fleet tracking, Web mining

## Common Tasks
- `npm run dev` - Start development server
- `npm run build` - Create production build
- `npm run preview` - Preview production build locally
- Development server auto-reloads on file changes

## Project Structure
- `src/components/` - Reusable UI components
- `src/pages/` - Main application pages and route components
- `src/contexts/` - React Context providers (auth, theme, etc.)
- `src/App.tsx` - Main application component with routing
- `src/main.tsx` - Application entry point

## Notes for Development
- TypeScript language server may show module resolution errors in VS Code, but builds work correctly
- Build process is optimized and includes code splitting
- Large bundle warning is expected due to Material-UI and mapping libraries
- Authentication state persists across browser sessions via localStorage