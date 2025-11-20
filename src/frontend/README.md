# RealEstateIntel Frontend

## Overview
Modern React/TypeScript dashboard for property investment analysis.

## Features
- **Property Search**: City, address, price input
- **Real-time Analysis**: Calls Agent Orchestrator API
- **Results Display**: Valuation metrics, decision, risks, opportunities
- **PDF Download**: Generate investment reports
- **Responsive Design**: Mobile-friendly UI
- **Modern UX**: Gradient backgrounds, smooth animations

## Technology Stack
- **React 18**
- **TypeScript**
- **Vite**: Build tool
- **Axios**: HTTP client

## Configuration
Vite dev server proxies API requests to `http://localhost:8001` (Agent Orchestrator).

## Running Locally

### Install Dependencies
```bash
npm install
```

### Run Development Server
```bash
npm run dev
```

Runs on `http://localhost:3000`

### Build for Production
```bash
npm run build
```

## Project Structure
```
src/
├── components/
│   └── PropertySearch.tsx    # Main search + results component
├── App.tsx                    # Root component
├── main.tsx                   # Entry point
└── index.css                  # Global styles
```

## Components

### PropertySearch
- Input form for property details
- Loading states
- Results display with metrics grid
- PDF download button

## API Integration

### Analyze Property
```typescript
const response = await axios.post('/api/agent/analyze', {
  address,
  city,
  price_ils: parseFloat(price),
  size_sqm: 90,
  rooms: 3,
  floor: 2,
  year_built: 2015
})
```

### Download Report
```typescript
const response = await axios.post(
  'http://localhost:8080/api/report/generate',
  {...},
  { responseType: 'blob' }
)
```

## Styling
- **CSS Variables**: Consistent color scheme
- **Gradient Backgrounds**: Premium feel
- **Card UI**: White cards with shadows
- **Color-coded Decisions**:
  - Buy: Green (#10b981)
  - Hold: Orange (#f59e0b)
  - Pass: Red (#ef4444)

## Build & Deploy

### Production Build
```bash
npm run build
```

Output: `dist/` directory

### Docker
```dockerfile
FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
```

## Development

### Adding New Features
1. Create component in `src/components/`
2. Import in `App.tsx`
3. Add routing if needed
4. Update TypeScript types

### Code Quality
- **TypeScript**: Strict mode enabled
- **ESLint**: Code linting (configured)
- **Type Safety**: All components typed

## Environment Variables
Create `.env.local`:
```bash
VITE_API_URL=http://localhost:8001
```

## Deployment
- **Vercel**: `vercel deploy`
- **Netlify**: `netlify deploy`
- **Azure Static Web Apps**: `az staticwebapp deploy`
