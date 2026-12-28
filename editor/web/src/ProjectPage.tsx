import {AlertDialog} from '@astryxdesign/core/AlertDialog';
import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {Heading} from '@astryxdesign/core/Heading';
import {ProgressBar} from '@astryxdesign/core/ProgressBar';
import {Text} from '@astryxdesign/core/Text';
import {TextArea} from '@astryxdesign/core/TextArea';
import {type FormEvent, useCallback, useEffect, useState} from 'react';
import {api, errorText, isBusy, type Project, STATUS_LABEL} from './api';
import {Cuts} from './Cuts';

const IDEAS = ['Deixe a legenda maior', 'Corte mais rápido', 'Use menos zoom', 'Tire a frase do início'];

export function ProjectPage({id}: {id: string}) {
  const [project, setProject] = useState<Project | null>();
  const [picked, setPicked] = useState<number>();
  const [prompt, setPrompt] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [confirm, setConfirm] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(() => api<Project>('GET', `/projects/${id}`).then(setProject, e => {
    setError(errorText(e));
    setProject(p => p ?? null);
  }), [id]);
  useEffect(() => { load(); }, [load]);

  const versions = project?.versions ?? [];
  const last = versions.at(-1);
  const busy = isBusy(last);
  useEffect(() => {
    if (!busy) return;
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, [busy, load]);

  const ready = versions.filter(v => v.status === 'ready');
  const long = project?.kind === 'long';
  const shown = long ? undefined : ready.find(v => v.n === picked) ?? ready.at(-1);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!prompt.trim()) return setError('Escreva o que você quer ajustar.');
    setError('');
    setSending(true);
    try {
      await api('POST', `/projects/${id}/versions`, {prompt, base_n: shown?.n});
      setPrompt('');
      setPicked(undefined);
      await load();
    } catch (err) {
      setError(errorText(err));
    }
    setSending(false);
  }

  async function remove() {
    setDeleting(true);
    try {
      await api('DELETE', `/projects/${id}`);
      location.hash = project?.parent_id ? `/v/${project.parent_id}` : '/';
    } catch (err) {
      setError(errorText(err));
      setConfirm(false);
      setDeleting(false);
    }
  }

  if (project === undefined) return <main aria-busy="true">{error && <Banner status="error" title={error} />}</main>;
  if (!project) return (
    <main className="narrow">
      <Heading level={1}>Vídeo não encontrado</Heading>
      <Button label="Ver seus vídeos" href="#/" variant="primary" />
    </main>
  );

  const file = shown && `/prontos/${shown.id}`, name = `reel-v${shown?.n}`;
  return (
    <main className={long ? 'long' : 'editor'}>
      {!long && <section className="stage" aria-label="Vídeo">
        <div className="frame">
          {file ? <video key={file} src={`${file}.mp4`} poster={`${file}.jpg`} controls playsInline />
            : <p role="status">{last && (busy ? STATUS_LABEL[last.status] : 'A edição não terminou')}</p>}
        </div>
        {file && <Button label={`Baixar versão ${shown.n}`} href={`${file}.mp4?baixar=${name}.mp4`} variant="secondary" />}
        {file && <Button label="Baixar capa" href={`${file}.jpg?baixar=${name}-capa.jpg`} variant="ghost" />}
      </section>}

      <section className="talk">
        {project.parent_id && <a className="back" href={`#/v/${project.parent_id}`}>Todos os cortes</a>}
        <Heading level={1}>{project.title}</Heading>
        <ol>
          {versions.map(v => {
            const st = v.status;
            return (
              <li key={v.id}>
                <div className="head">
                  <Text weight="medium">{long ? 'Escolha dos cortes' : `Versão ${v.n}`}</Text>
                  {st === 'ready' && !long && (v.n === shown?.n ? <Text type="supporting" color="secondary">Em exibição</Text>
                    : <Button label="Ver" tooltip={`Ver versão ${v.n}`} size="sm" variant="ghost" onClick={() => setPicked(v.n)} />)}
                </div>
                {v.prompt && <Text as="p" color="secondary">Você pediu: {v.prompt}</Text>}
                {st === 'ready' && <Text as="p">{v.message}{v.duration ? ` ${Math.round(v.duration)} segundos.` : ''}</Text>}
                {st === 'failed' && <Banner status="error" title={v.message || 'A edição parou no meio. Envie o pedido de novo.'} />}
                {isBusy(v) && <ProgressBar label={STATUS_LABEL[st]} isIndeterminate />}
                {isBusy(v) && <Text type="supporting" color="secondary">{st === 'waiting' ? 'No Claude Code, peça “decida as edições pendentes do OSLO Video Editor”.' : `${long ? 'Pode passar de uma hora.' : 'Leva alguns minutos.'} Você pode fechar a página. Deixe só o programa aberto.`}</Text>}
              </li>
            );
          })}
        </ol>
        {long && ready.length > 0 && <Cuts parent={project.id} />}
        <form onSubmit={submit}>
          {!(long && ready.length) && <TextArea label={ready.length ? 'O que você quer mudar' : 'O que você quer neste vídeo'} rows={3} htmlMaxLength={2000} value={prompt} onChange={setPrompt} isDisabled={busy}
            description={shown && last && shown.n !== last.n && !busy ? `O ajuste parte da versão ${shown.n}, que está em exibição.` : undefined}
            placeholder={long ? 'Ex.: priorize dicas práticas' : 'Ex.: comece pela segunda frase e troque o título'} />}
          {ready.length > 0 && !busy && !long && (
            <div className="ideas" role="group" aria-label="Sugestões de ajuste">
              {IDEAS.map(i => <Button key={i} label={i} size="sm" onClick={() => setPrompt(p => (p.trim() ? `${p.trim()}. ${i}` : i))} />)}
            </div>
          )}
          {error && <Banner status="error" title={error} />}
          <div className="row">
            {!(long && ready.length) && <Button label={long ? 'Tentar de novo' : ready.length ? 'Pedir ajuste' : 'Criar reel'} type="submit" variant="primary" isLoading={sending} isDisabled={busy} />}
            <Button label={project.kind === 'cut' ? 'Excluir corte' : long ? 'Excluir vídeo e cortes' : 'Excluir vídeo'} variant="ghost" isDisabled={busy} onClick={() => setConfirm(true)} />
          </div>
        </form>
      </section>
      <AlertDialog isOpen={confirm} onOpenChange={setConfirm} title={project.kind === 'cut' ? 'Excluir este corte?' : 'Excluir este vídeo?'} actionLabel="Excluir" isActionLoading={deleting} onAction={remove}
        description={project.kind === 'cut' ? 'Todas as versões deste corte são apagadas. Os outros cortes continuam. Não dá para desfazer.'
          : `O vídeo bruto e ${long ? 'todos os cortes' : 'todas as versões'} são apagados. O arquivo original, na pasta de onde você enviou, continua lá.`} />
    </main>
  );
}
