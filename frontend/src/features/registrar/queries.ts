import { useQuery } from "@tanstack/react-query";

import {
  getRegistrarActions,
  listCallsForTerm,
  listTerms,
} from "./actions";

export const registrarActionKeys = {
  actions: (thesisId: string) => ["registrar", "actions", thesisId] as const,
  terms: ["registrar", "terms"] as const,
  calls: (termId: string) => ["registrar", "calls", termId] as const,
};

export function useRegistrarActions(thesisId: string, enabled = true) {
  return useQuery({
    queryKey: registrarActionKeys.actions(thesisId),
    enabled: enabled && Boolean(thesisId),
    queryFn: () => getRegistrarActions(thesisId),
  });
}

export function useRegistrarTerms(enabled = true) {
  return useQuery({
    queryKey: registrarActionKeys.terms,
    enabled,
    queryFn: listTerms,
  });
}

export function useRegistrarCalls(termId: string, enabled = true) {
  return useQuery({
    queryKey: registrarActionKeys.calls(termId),
    enabled: enabled && Boolean(termId),
    queryFn: () => listCallsForTerm(termId),
  });
}
