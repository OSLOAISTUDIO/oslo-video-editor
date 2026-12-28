import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {FileInput} from '@astryxdesign/core/FileInput';
import {Heading} from '@astryxdesign/core/Heading';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {Selector} from '@astryxdesign/core/Selector';
import {Switch} from '@astryxdesign/core/Switch';
import {Text} from '@astryxdesign/core/Text';
import {TextArea} from '@astryxdesign/core/TextArea';
import {TextInput} from '@astryxdesign/core/TextInput';
import {type FormEvent, useEffect, useRef, useState} from 'react';
import {api, type Brand, errorText, upload} from './api';

const FONTS = ['Montserrat', 'Inter', 'Poppins', 'Anton', 'Bebas Neue', 'Archivo Black'];
const EMPTY: Brand = {
  name: '', segment: '', audience: '', tone: '', vocabulary: '', cta: '', notes: '', color_text: '#FFFFFF', color_highlight: '#FFD400',
  color_box: '#0A0A0A', font: 'Montserrat', uppercase: true, pace: 'dinamico', logo_key: null, music_key: null,
};
const STEPS = ['Conte sobre a sua marca', 'Escolha o visual dos vídeos', 'Defina o jeito de editar'];

/** Onboarding (sem brand: um passo por vez) e página Marca (tudo junto) usam os mesmos campos. */
export function BrandForm({brand, onSaved}: {brand?: Brand; onSaved: (b: Brand) => void}) {
  const [b, setB] = useState<Brand>(brand ?? EMPTY);
  const [logo, setLogo] = useState<File | null>(null);
  const [music, setMusic] = useState<File | null>(null);
  const [step, setStep] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const title = useRef<HTMLHeadingElement>(null);
  const set = <K extends keyof typeof b>(k: K) => (v: (typeof b)[K]) => { setSaved(false); setB(x => ({...x, [k]: v})); };
  const last = !!brand || step === STEPS.length - 1;
  const show = (i: number) => !!brand || step === i;

  useEffect(() => { if (step) title.current?.focus(); }, [step]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError('');
    if (!b.name.trim()) return setError('Informe o nome da marca.');
    if (!last) return setStep(step + 1);
    setBusy(true);
    try {
      const row = {...b};
      if (logo) row.logo_key = await upload('logo', logo);
      if (music) row.music_key = await upload('music', music);
      const r = await api<Brand>('PUT', '/brand', row);
      setB(r); setLogo(null); setMusic(null); setSaved(true);
      onSaved(r);
    } catch (err) {
      setError(errorText(err));
    }
    setBusy(false);
  }

  const color = (k: 'color_text' | 'color_highlight' | 'color_box', label: string) => (
    <label className="color">
      <input type="color" value={b[k]} onChange={e => set(k)(e.target.value.toUpperCase())} />
      <span>{label}</span>
    </label>
  );

  return (
    <main className={`brand${show(1) ? ' with-preview' : ''}`}>
      <form onSubmit={submit} noValidate>
        {brand ? <Heading level={1}>Marca</Heading> : (
          <header>
            <h1 ref={title} tabIndex={-1}>{STEPS[step]}</h1>
            <Text color="secondary">Passo {step + 1} de {STEPS.length}. Você pode mudar tudo depois, em Marca.</Text>
          </header>
        )}

        {show(0) && (
          <section>
            {brand && <Heading level={2}>Sua marca</Heading>}
            <TextInput label="Nome da marca" isRequired value={b.name} onChange={set('name')} />
            <TextInput label="O que a empresa faz" placeholder="Ex.: clínica odontológica em Curitiba" value={b.segment} onChange={set('segment')} />
            <TextInput label="Quem assiste aos vídeos" placeholder="Ex.: pais de crianças pequenas" value={b.audience} onChange={set('audience')} />
            <TextInput label="Tom da comunicação" placeholder="Ex.: direto e calmo" value={b.tone} onChange={set('tone')} />
            <TextArea label="Nomes e termos próprios" rows={2} htmlMaxLength={1000} value={b.vocabulary} onChange={set('vocabulary')}
              description="Pessoas, produtos e siglas, escritos como devem aparecer na legenda." />
          </section>
        )}
        {show(1) && (
          <section>
            {brand && <Heading level={2}>Visual</Heading>}
            <Selector label="Fonte da legenda" options={FONTS} value={b.font} onChange={v => v && set('font')(v)} />
            <Switch label="Legenda em maiúsculas" value={b.uppercase} onChange={v => set('uppercase')(v)} />
            <fieldset>
              <legend>Cores</legend>
              {color('color_text', 'Legenda')}
              {color('color_highlight', 'Palavra falada')}
              {color('color_box', 'Fundo do título')}
            </fieldset>
            <FileInput label="Logo" isOptional accept="image/png,image/jpeg,image/webp" maxSize={5 * 2 ** 20} value={logo}
              onChange={f => setLogo(f as File | null)} placeholder={b.logo_key ? 'Trocar o logo salvo' : 'Escolher arquivo'}
              description="Aparece no canto do vídeo. PNG com fundo transparente funciona melhor." />
            {b.logo_key && <Button label="Remover o logo" size="sm" variant="ghost" onClick={() => set('logo_key')(null)} />}
          </section>
        )}
        {show(2) && (
          <section>
            {brand && <Heading level={2}>Edição</Heading>}
            <div>
              <Text type="label" display="block" color="secondary">Ritmo</Text>
              <SegmentedControl label="Ritmo" layout="fill" value={b.pace} onChange={set('pace')}>
                <SegmentedControlItem value="calmo" label="Calmo" />
                <SegmentedControlItem value="dinamico" label="Dinâmico" />
                <SegmentedControlItem value="acelerado" label="Acelerado" />
              </SegmentedControl>
            </div>
            <TextInput label="Chamada final" placeholder="Ex.: Fale com a gente" value={b.cta} onChange={set('cta')} />
            <FileInput label="Música de fundo" isOptional accept="audio/*" maxSize={30 * 2 ** 20} value={music}
              onChange={f => setMusic(f as File | null)} placeholder={b.music_key ? 'Trocar a música salva' : 'Escolher arquivo'}
              description="O volume baixa sozinho quando alguém fala. Envie só música que você tem direito de usar." />
            {b.music_key && <Button label="Remover a música" size="sm" variant="ghost" onClick={() => set('music_key')(null)} />}
            <TextArea label="Regras de edição" rows={3} htmlMaxLength={1000} value={b.notes} onChange={set('notes')}
              placeholder="Ex.: nunca cortar a saudação inicial" />
          </section>
        )}

        {error && <Banner status="error" title={error} />}
        {saved && brand && <Banner status="success" title="Marca salva. Vale para as próximas edições." />}
        <div className="row">
          <Button label={brand ? 'Salvar marca' : last ? 'Salvar e enviar um vídeo' : 'Continuar'} type="submit" variant="primary" isLoading={busy} />
          {!brand && step > 0 && <Button label="Voltar" variant="ghost" onClick={() => setStep(step - 1)} />}
        </div>
      </form>
      {show(1) && <Preview b={b} />}
    </main>
  );
}

const SAMPLE = ['É assim que', 'a legenda aparece', 'no seu vídeo'].map(l => l.split(' '));
const FLAT = SAMPLE.flatMap((l, i) => l.map((_, j) => [i, j]));

function Preview({b}: {b: Brand}) {
  const [t, setT] = useState(0);
  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const id = setInterval(() => setT(x => (x + 1) % FLAT.length), 450);
    return () => clearInterval(id);
  }, []);
  const [line, word] = FLAT[t];
  const n = parseInt(b.color_box.slice(1), 16);
  const light = 0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255) > 150;
  return (
    <aside aria-label="Prévia da legenda">
      <div className="frame" style={{fontFamily: `"${b.font}"`, fontWeight: 700}}>
        <p className="title" style={{background: b.color_box, color: light ? '#0A0A0A' : '#FFFFFF'}}>{b.name || 'Sua marca'}</p>
        <p className="caption" aria-hidden="true" style={{color: b.color_text, textTransform: b.uppercase ? 'uppercase' : 'none'}}>
          {SAMPLE[line].map((w, i) => <span key={i} style={i === word ? {color: b.color_highlight} : undefined}>{w} </span>)}
        </p>
      </div>
    </aside>
  );
}
