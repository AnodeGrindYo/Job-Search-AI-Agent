import { http, type QueryParams } from "../http";
import type { Loose, Opening } from "../types";

export interface OpeningListResult extends Loose {
  items?: Opening[];
  openings?: Opening[];
  total?: number;
}

export const openingsApi = {
  list: (query?: QueryParams) => http.get<OpeningListResult>("/openings", query),
  get: (openingId: number) => http.get<Loose>(`/openings/${openingId}`),
};
