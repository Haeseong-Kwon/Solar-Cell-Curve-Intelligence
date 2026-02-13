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
  measured_at: string;
}

export type IVDataPoint = {
  voltage: number;
  currentDensity: number;
  originalCurrentDensity: number; // For keeping track when flipped
};
