# VEXORIANT Industrial AI

**Smart Industries. Predictive Intelligence.**

An industrial IoT monitoring and predictive-maintenance dashboard built with React, TypeScript and Vite.

## Features
- Industrial overview with equipment health KPIs
- Live simulated telemetry for motors, transformers, pumps and compressors
- Temperature, vibration, current and voltage monitoring
- Threshold-based condition classification and operator recommendations
- Equipment search, alert centre and CSV report export
- Responsive dark industrial interface
- Analytics trend chart

## Run locally
```bash
npm install
npm run dev
``

## Production build
```bash
npm run build
npm run preview
``

## Deploy to Vercel
Import this repository into Vercel. Select **Vite** as the framework preset, use `npm run build` as the build command and `dist` as the output directory. No environment variables are required for the demo.

## Important demo limitation
This starter version uses generated demo telemetry and transparent threshold rules. It is not connected to physical PLC/SCADA/IoT devices and does not contain a trained failure-prediction model. Before operational use, integrate authenticated sensor ingestion, validated plant data, model evaluation, access controls and safety-reviewed alert workflows.

Created for the VEXORIANT project portfolio.
