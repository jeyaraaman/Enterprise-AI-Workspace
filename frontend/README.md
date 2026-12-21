# Enterprise AI Workspace — Frontend

The frontend application for Enterprise AI Workspace, built using Next.js, React, TypeScript and Tailwind CSS.

## Technology Stack

- Next.js 16
- React 19
- TypeScript
- Tailwind CSS 4
- Axios
- React Markdown
- Lucide React
- Radix UI

## Project Structure

```text
frontend/
├── app/
│   ├── documents/
│   ├── login/
│   ├── globals.css
│   ├── layout.tsx
│   └── page.tsx
├── lib/
│   └── api.ts
├── public/
├── types/
├── package.json
└── tsconfig.json
```

## Getting Started

### Prerequisites

- Node.js
- npm
- Backend API running locally

### Install dependencies

```bash
npm install
```

### Start development server

```bash
npm run dev
```

Open http://localhost:3000.

## Available Commands

| Command | Description |
|---|---|
| `npm run dev` | Start development server |
| `npm run build` | Create production build |
| `npm run start` | Start production server |
| `npm run lint` | Run ESLint |

## Backend Integration

The frontend communicates with the FastAPI backend through API requests.

Configure the backend API URL in the frontend environment configuration as required by the application.

Do not commit local environment files or credentials.

## Development

The application uses the Next.js App Router and TypeScript for its frontend implementation.