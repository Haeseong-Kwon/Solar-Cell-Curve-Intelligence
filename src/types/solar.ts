export type ScanDirection = 'forward' | 'backward';

export interface SolarCell {
  id: string;
  name: string;
  material?: string;
  active_area_cm2: number;
  created_at: string;
}

export interface IVMeasurement {
  id: string;
  cell_id: string;
  voltage_v: number;
  current_a: number;
  current_density_ma_cm2: number;
  scan_direction: ScanDirection;
  measured_at: string;
}

export type IVDataPoint = {
  voltage: number;
  currentDensity: number;
  scanDirection?: ScanDirection;
  isFitted?: boolean;
};

export interface ResistanceData {
  rs_ohm_cm2: number;
  rsh_ohm_cm2: number;
  rs_status: 'Good' | 'Check Contact' | 'High Loss';
  rsh_status: 'Good' | 'Leakage Detected' | 'High Leakage';
}

export interface HysteresisResult {
  index: number;
  forwardArea: number;
  backwardArea: number;
}

export interface SimulationParams {
  rs_ohm_cm2: number;
  rsh_ohm_cm2: number;
  n_ideality: number;
  jph_ma_cm2: number;
  temperature_k: number;
}

export interface SimulationDraft extends SimulationParams {
  id: string;
  name: string;
  created_at: string;
}

export interface StabilityPoint {
  hours: number;
  pce: number;
  isPredicted?: boolean;
}
