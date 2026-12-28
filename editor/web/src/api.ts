export type Brand = {
  name: string; segment: string; audience: string; tone: string; vocabulary: string; cta: string; notes: string;
  color_text: string; color_highlight: string; color_box: string; font: string; uppercase: boolean; pace: string;
  logo_key: string | null; music_key: string | null;
};
export type State = {ai: {provider: string; url: string; model: string} | null; brand: Brand | null; folder: string};
export type Status = 'queued' | 'transcribing' | 'planning' | 'waiting' | 'rendering' | 'ready' | 'failed';
export type Version = {id: string; n: number; base_n: number | null; prompt: string; status: Status; message: string; duration: number | null; created_at: string};
export type Project = {id: string; title: string; kind: 'reel' | 'long' | 'cut'; parent_id: string | null; clips: number | null; created_at: string; versions: Version[]};

export async function api<T>(method: string, path: string, body?: object): Promise<T> {
  const res = await fetch(`/api${path}`, {method, headers: {'content-type': 'application/json'}, body: body && JSON.stringify(body)}).catch(() => {
    throw new Error('O editor está fechado. Abra o programa de novo e tente outra vez.');
  });
  const json = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(json.error ?? 'Algo falhou. Tente de novo.');
  return json;
}

export async function upload(kind: 'video' | 'logo' | 'music', file: File, onProgress?: (pct: number) => void) {
  return new Promise<string>((resolve, reject) => {
    const x = new XMLHttpRequest(); // fetch não informa o progresso do envio
    x.upload.onprogress = e => onProgress?.((e.loaded / e.total) * 100);
    x.onload = () => {
      const r = JSON.parse(x.responseText);
      if (x.status < 300) resolve(r.key);
      else reject(new Error(r.error));
    };
    x.onerror = () => reject(new Error('O envio parou no meio. Confira se o editor está aberto e tente de novo.'));
    x.open('POST', `/api/upload?kind=${kind}`);
    x.setRequestHeader('content-type', file.type || (kind === 'video' ? 'video/mp4' : 'application/octet-stream'));
    x.send(file);
  });
}

export const latest = (p: Project) => p.versions[p.versions.length - 1];
export const isBusy = (v?: Version) => !!v && !['ready', 'failed'].includes(v.status);
export const STATUS_LABEL: Record<Status, string> = {
  queued: 'Na fila', transcribing: 'Transcrevendo a fala', planning: 'Decidindo os cortes', waiting: 'Esperando o Claude Code decidir', rendering: 'Montando o vídeo',
  ready: 'Pronto', failed: 'Não terminou',
};
export const errorText = (e: unknown) => (e instanceof Error ? e.message : 'Algo falhou. Tente de novo.');
