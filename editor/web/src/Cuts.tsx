import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {useCallback, useEffect, useState} from 'react';
import {api, isBusy, latest, type Project, STATUS_LABEL} from './api';

/** Cortes de um vídeo longo: capa, título e estado de cada um. */
export function Cuts({parent}: {parent: string}) {
  const [items, setItems] = useState<Project[]>();
  const [error, setError] = useState(false);

  const load = useCallback(() => api<Project[]>('GET', `/projects/${parent}/cuts`).then(r => { setItems(r); setError(false); }, () => setError(true)), [parent]);
  useEffect(() => { load(); }, [load]);
  const busy = items?.some(p => isBusy(latest(p)));
  useEffect(() => {
    if (!busy) return;
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, [busy, load]);

  if (error) return <Banner status="error" title="Os cortes não carregaram. Confira se o editor está aberto." endContent={<Button label="Tentar de novo" size="sm" onClick={load} />} />;
  return (
    <ul className="cuts" aria-label="Cortes">
      {items?.map(p => {
        const v = latest(p), st = v.status, cover = p.versions.findLast(x => x.status === 'ready');
        return (
          <li key={p.id}>
            <a href={`#/v/${p.id}`}>
              <span className="frame">
                {cover ? <img src={`/prontos/${cover.id}.jpg`} alt="" /> : <span className="wait">{STATUS_LABEL[st]}</span>}
              </span>
              <span className="name">{p.title}</span>
              <span className="meta" data-status={st}>{st === 'ready' && v.duration ? `${Math.round(v.duration)} segundos` : STATUS_LABEL[st]}</span>
            </a>
          </li>
        );
      })}
    </ul>
  );
}
