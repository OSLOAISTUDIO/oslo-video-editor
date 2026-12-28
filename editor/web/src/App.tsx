import {Button} from '@astryxdesign/core/Button';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {useEffect, useState} from 'react';
import {api, type State} from './api';
import {BrandForm} from './BrandForm';
import {ClaudePage} from './ClaudePage';
import {KeyPage} from './KeyPage';
import logo from './logo.svg?raw';
import {ProjectPage} from './ProjectPage';
import {Projects} from './Projects';

const Logo = () => <span className="logo" dangerouslySetInnerHTML={{__html: logo}} />;

function useHash() {
  const [hash, setHash] = useState(location.hash);
  useEffect(() => {
    const f = () => {
      setHash(location.hash);
      scrollTo(0, 0);
    };
    addEventListener('hashchange', f);
    return () => removeEventListener('hashchange', f);
  }, []);
  return hash.replace(/^#\/?/, '');
}

export function App() {
  const [state, setState] = useState<State>();
  const [error, setError] = useState(false);
  const route = useHash();
  useEffect(() => { api<State>('GET', '/state').then(setState, () => setError(true)); }, []);

  if (error)
    return (
      <main className="narrow">
        <Logo />
        <Heading level={1}>O editor está fechado</Heading>
        <Text as="p" color="secondary">Abra o programa de novo e recarregue esta página.</Text>
        <Button label="Recarregar" variant="primary" onClick={() => location.reload()} />
      </main>
    );
  if (!state) return <main aria-busy="true" />;
  const {brand} = state;
  if (!state.key || !brand)
    return (
      <>
        <header className="bar"><Logo /></header>
        {!state.key ? <KeyPage state={state} onSaved={setState} /> : <BrandForm onSaved={b => { setState({...state, brand: b}); location.hash = '/'; }} />}
      </>
    );

  const current = (on: boolean) => (on ? 'page' as const : undefined);
  return (
    <>
      <header className="bar">
        <a href="#/" aria-label="OSLO Video Editor, início"><Logo /></a>
        <nav aria-label="Principal">
          <a href="#/" aria-current={current(!['marca', 'chave', 'claude'].includes(route))}>Vídeos</a>
          <a href="#/marca" aria-current={current(route === 'marca')}>Marca</a>
          <a href="#/claude" aria-current={current(route === 'claude')}>Claude</a>
          <a href="#/chave" aria-current={current(route === 'chave')}>Chave de IA</a>
        </nav>
      </header>
      {route === 'marca' ? <BrandForm brand={brand} onSaved={b => setState({...state, brand: b})} />
        : route === 'chave' ? <KeyPage state={state} onSaved={setState} />
        : route === 'claude' ? <ClaudePage />
        : route.startsWith('v/') ? <ProjectPage key={route} id={route.slice(2)} />
        : <Projects brand={brand} />}
    </>
  );
}
