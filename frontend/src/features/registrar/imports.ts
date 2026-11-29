import { ApiRequestError, api, isApiProblem } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";

type CsvTemplateList = components["schemas"]["CsvTemplateList"];
type CsvImportBatchList = components["schemas"]["CsvImportBatchList"];
type CsvImportBatchDetail = components["schemas"]["CsvImportBatchDetail"];
type CsvImportStatus = string;

export async function listRegistrarImportTemplates(): Promise<CsvTemplateList> {
  return unwrap(
    await api.GET("/api/v1/registrar/import-templates"),
  );
}

export async function listRegistrarImports(params: {
  templateId?: string;
  status?: CsvImportStatus;
  limit?: number;
  offset?: number;
} = {}): Promise<CsvImportBatchList> {
  return unwrap(
    await api.GET("/api/v1/registrar/imports", {
      params: {
        query: {
          template_id: params.templateId,
          status: params.status,
          limit: params.limit ?? 100,
          offset: params.offset ?? 0,
        },
      },
    }),
  );
}

export async function getRegistrarImport(
  batchId: string,
): Promise<CsvImportBatchDetail> {
  return unwrap(
    await api.GET("/api/v1/registrar/imports/{batch_id}", {
      params: { path: { batch_id: batchId } },
    }),
  );
}

export async function uploadRegistrarImport(
  file: File,
): Promise<CsvImportBatchDetail> {
  const form = new FormData();
  form.append("file", file);
  return unwrap(
    await api.POST("/api/v1/registrar/imports", {
      body: form as unknown as { file: string },
    }),
  );
}

export async function applyRegistrarImport(
  batchId: string,
): Promise<CsvImportBatchDetail> {
  return unwrap(
    await api.POST("/api/v1/registrar/imports/{batch_id}/apply", {
      params: { path: { batch_id: batchId } },
    }),
  );
}

export async function discardRegistrarImport(
  batchId: string,
): Promise<CsvImportBatchDetail> {
  return unwrap(
    await api.DELETE("/api/v1/registrar/imports/{batch_id}", {
      params: { path: { batch_id: batchId } },
    }),
  );
}

export async function downloadCsv(path: string): Promise<void> {
  const response = await fetch(path, {
    credentials: "same-origin",
    headers: { Accept: "text/csv" },
  });
  if (!response.ok) {
    const problem: unknown = await response.json().catch(() => null);
    throw new ApiRequestError(
      response.status,
      isApiProblem(problem) ? problem : undefined,
    );
  }
  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = /filename="?([^";]+)"?/i.exec(disposition);
  const filename = match?.[1] ?? "download.csv";
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export async function downloadRegistrarImportTemplate(
  templateId: string,
): Promise<void> {
  await downloadCsv(
    `/api/v1/registrar/import-templates/${encodeURIComponent(templateId)}`,
  );
}

export async function downloadRegistrarImportErrors(
  batchId: string,
): Promise<void> {
  await downloadCsv(
    `/api/v1/registrar/imports/${encodeURIComponent(batchId)}/errors`,
  );
}
