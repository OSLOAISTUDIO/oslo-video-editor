import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {FileInput} from '@astryxdesign/core/FileInput';
import {Heading} from '@astryxdesign/core/Heading';
import {ProgressBar} from '@astryxdesign/core/ProgressBar';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {Slider} from '@astryxdesign/core/Slider';
import {Text} from '@astryxdesign/core/Text';
import {TextArea} from '@astryxdesign/core/TextArea';
import {type FormEvent, useCallback, useEffect, useState} from 'react';
import {api, type Brand, errorText, isBusy, latest, type Project, STATUS_LABEL, upload} from './api';

const MAX_SECONDS = 300, MAX_LONG = 5400, MIN_PER_CUT = 40; // iguais aos de worker.py

/** null quando o navegador não sabe ler o formato; worker.py confere de novo. */
function videoSeconds(file: File) {
  return new Promise<number | null>(resolve => {
    const v = document.createElement('video');
    const done = (s: number | null) => { URL.revokeObjectURL(v.src); resolve(s); };
    v.preload = 'metadata';
    v.onloadedmetadata = () => done(Number.isFinite(v.duration) ? v.duration : null);
    v.onerror = () => done(null);
    v.src = URL.createObjectURL(file);
  });
}

export function Projects({brand}: {brand: Brand}) {
  const [items, setItems] = useState<Project[]>();
  const [file, setFile] = useState<File | null>(null);
  const [mode, setMode] = useState('reel');
  const [clips, setClips] = useState(5);
  const [prompt, setPrompt] = useState('');
  const long = mode === 'cortes';
  const [progress, setProgress] = useState<number>();
  const [error, setError] = useState('');
  const [loadError, setLoadError] = useState(false);

  const load = useCallback(() => api<Project[]>('GET', '/projects').then(r => { setItems(r); setLoadError(false); }, () => setLoadError(true)), []);
  useEffect(() => { load(); }, [load]);
  const busy = items?.some(p => isBusy(latest(p)));
  useEffect(() => {
    if (!busy) return;
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, [busy, load]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError('');
    if (!file) return setError('Escolha o vídeo que você quer editar.');
    const secs = await videoSeconds(file);
    if (secs && !long && secs > MAX_SECONDS) return setError('O vídeo passa de 5 minutos. Escolha "Vários cortes" ou envie um trecho menor.');
    if (secs && long && secs > MAX_LONG) return setError('O vídeo passa de 90 minutos. Envie em partes.');
    if (secs && long && secs < clips * MIN_PER_CUT) return setError(`O vídeo é curto para ${clips} cortes. Peça menos cortes ou envie um vídeo com pelo menos ${Math.ceil(clips * MIN_PER_CUT / 60)} minutos.`);
    setProgress(0);
    try {
      const source_key = await upload('video', file, setProgress);
      const {id} = await api<{id: string}>('POST', '/projects', {source_key, title: file.name.replace(/\.\w+$/, '').slice(0, 80), prompt, ...(long && {clips})});
      location.hash = `/v/${id}`;
    } catch (err) {
      setError(errorText(err));
      setProgress(undefined);
    }
  }

  return (
    <main className="home">
      <form onSubmit={submit}>
        <Heading level={1}>{long ? 'Novos cortes' : 'Novo reel'}</Heading>
        <SegmentedControl label="O que criar" layout="fill" value={mode} onChange={m => { setMode(m); setError(''); }} isDisabled={progress !== undefined}>
          <SegmentedControlItem value="reel" label="Um reel" />
          <SegmentedControlItem value="cortes" label="Vários cortes" />
        </SegmentedControl>
        <FileInput label={long ? 'Vídeo longo' : 'Vídeo bruto'} mode="dropzone" accept="video/*" maxSize={10 * 2 ** 30} value={file} isDisabled={progress !== undefined}
          onChange={f => setFile(f as File | null)} placeholder="Arraste ou escolha o vídeo" description={long ? 'Até 90 minutos. Os cortes saem na vertical, com a câmera em quem está falando.' : 'Até 5 minutos. O reel sai com até 120 segundos.'} />
        {long && <Slider label="Quantidade de cortes" min={3} max={10} value={clips} onChange={setClips} valueDisplay="text" isDisabled={progress !== undefined} />}
        <TextArea label={long ? 'O que você quer nos cortes' : 'O que você quer neste vídeo'} isOptional rows={3} htmlMaxLength={2000} value={prompt} onChange={setPrompt}
          placeholder={long ? 'Ex.: priorize dicas práticas e deixe de fora a apresentação' : 'Ex.: comece pela frase mais forte e corte as pausas'} />
        {error && <Banner status="error" title={error} />}
        {progress === undefined ? <Button label={long ? 'Criar cortes' : 'Criar reel'} type="submit" variant="primary" />
          : <ProgressBar label="Copiando o vídeo" value={Math.round(progress)} hasValueLabel />}
        <Text type="supporting" color="secondary">Edição na identidade de {brand.name.replace(/\.$/, '')}.</Text>
      </form>
      <section aria-labelledby="lista">
        <Heading level={2} id="lista">Seus vídeos</Heading>
        {loadError && <Banner status="error" title="Seus vídeos não carregaram. Confira se o editor está aberto." endContent={<Button label="Tentar de novo" size="sm" onClick={load} />} />}
        {items?.length === 0 && <Text as="p" color="secondary">Seu primeiro reel aparece aqui, com todas as versões. Na primeira edição, o editor baixa o modelo que transcreve a fala (1,5 GB), uma vez só.</Text>}
        <ul className="videos">
          {items?.map(p => {
            const v = latest(p), st = v.status;
            return (
              <li key={p.id}>
                <a href={`#/v/${p.id}`}>
                  <span className="name">{p.title}</span>
                  <span className="meta" data-status={st}>{STATUS_LABEL[st]}</span>
                  <span className="meta">{p.kind === 'long' ? `${p.clips} cortes` : p.versions.length === 1 ? '1 versão' : `${p.versions.length} versões`}</span>
                  <time className="meta" dateTime={p.created_at}>{new Date(p.created_at).toLocaleDateString('pt-BR', {day: 'numeric', month: 'short'})}</time>
                </a>
              </li>
            );
          })}
        </ul>
      </section>
    </main>
  );
}
