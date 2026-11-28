import { create } from "zustand";

interface AtlasState {
  search: string;
  minTrips: number;
  selectedStationId: string | null;
  setSearch: (search: string) => void;
  setMinTrips: (minTrips: number) => void;
  selectStation: (id: string | null) => void;
  reset: () => void;
}

export const useAtlasStore = create<AtlasState>((set) => ({
  search: "",
  minTrips: 0,
  selectedStationId: null,
  setSearch: (search) => set({ search }),
  setMinTrips: (minTrips) => set({ minTrips }),
  selectStation: (selectedStationId) => set({ selectedStationId }),
  reset: () => set({ search: "", minTrips: 0, selectedStationId: null }),
}));
