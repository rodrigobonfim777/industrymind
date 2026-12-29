import {useEffect, useState} from 'react';
import {
  consultarAnalise, consultarModelo, executarAnalise, listarMotores, mensagem,
  type Analise, type Empresa, type Modelo, type Motor,
} from './api';

const percentual = new Intl.NumberFormat('pt-BR', {style: 'percent', maximumFractionDigits: 1});
const dataUtc = new Intl.DateTimeFormat('pt-BR', {
  dateStyle: 'short', timeStyle: 'short', timeZone: 'UTC',
});

export function Inteligencia({empresas}: {empresas: Empresa[]}) {
  const [motores, setMotores] = useState<Motor[] | null>(null);
  const [erroMotores, setErroMotores] = useState('');
  const [modelo, setModelo] = useState<Modelo | null>(null);
  const [erroModelo, setErroModelo] = useState('');
  const [codigo, setCodigo] = useState('');
  const [analise, setAnalise] = useState<Analise | null>(null);
  const [erroAnalise, setErroAnalise] = useState('');
  const [ocupado, setOcupado] = useState(false);

  useEffect(() => {
    void listarMotores().then(setMotores).catch(error => setErroMotores(mensagem(error)));
    void consultarModelo().then(setModelo).catch(error => setErroModelo(mensagem(error)));

    const id = new URLSearchParams(location.search).get('analise');
    if (id) {
      setOcupado(true);
      void consultarAnalise(id)
        .then(setAnalise)
        .catch(error => setErroAnalise(mensagem(error)))
        .finally(() => setOcupado(false));
    }
  }, []);

  async function analisar(alvo: string | number) {
    setOcupado(true);
    setErroAnalise('');
    setAnalise(null);
    const url = new URL(location.href);
    url.searchParams.delete('analise');
    history.replaceState(null, '', url);
    try {
      const resultado = await executarAnalise(alvo);
      setAnalise(resultado);
      url.searchParams.set('analise', resultado.id);
      url.hash = 'intelligence';
      history.replaceState(null, '', url);
      document.getElementById('intelligence')?.scrollIntoView();
    } catch (error) {
      setErroAnalise(mensagem(error));
    } finally {
      setOcupado(false);
    }
  }

  return <>
    <section className="panel industrial-panel" id="motors">
      <div className="panel-heading">
        <div><h2>Motores cadastrados</h2><p>Cadastros e medições do PostgreSQL</p></div>
        <span className="badge">{motores?.length ?? '—'}</span>
      </div>
      {erroMotores && <p className="error industrial-body" role="alert">{erroMotores}</p>}
      {motores === null && !erroMotores && <p className="empty" role="status">Carregando motores…</p>}
      {motores?.length === 0 && <p className="empty">Nenhum motor cadastrado.</p>}
      {!!motores?.length && <div className="table-wrapper"><table>
        <thead><tr><th>Motor</th><th>Empresa</th><th>Medições</th></tr></thead>
        <tbody>{motores.map(([id, empresaId, codigoMotor]) => <tr key={id}>
          <td>{codigoMotor}<small>ID {id}</small></td>
          <td>{empresas.find(empresa => empresa.id === empresaId)?.nome ?? `Empresa #${empresaId}`}</td>
          <td><button className="secondary" disabled={ocupado} onClick={() => void analisar(id)}>Analisar motor</button></td>
        </tr>)}</tbody>
      </table></div>}
    </section>

    <section className="panel industrial-panel" id="intelligence">
      <div className="panel-heading"><div>
        <h2>Diagnóstico de falha</h2>
        <p>Classificação da condição na hora da medição</p>
      </div></div>
      <div className="industrial-body">
        {erroModelo && <p className="error" role="alert">{erroModelo}</p>}
        {!modelo && !erroModelo && <p className="muted" role="status">Carregando modelo…</p>}
        {modelo && <>
          <dl className="industrial-metrics">
            <div><dt>Medições no CSV</dt><dd>{modelo.total_csv.toLocaleString('pt-BR')}</dd></div>
            <div><dt>Motores no CSV</dt><dd>{modelo.motores_csv}</dd></div>
            <div><dt>Precisão média no teste</dt><dd>{percentual.format(modelo.metricas.precisao_media)}</dd></div>
            <div><dt>Falhas identificadas no teste</dt><dd>{percentual.format(modelo.metricas.sensibilidade)}</dd></div>
          </dl>
          <p className="muted">Teste cronológico com {modelo.teste.medicoes} medições e {modelo.teste.falhas} falhas registradas.</p>
          <form className="analysis-controls" onSubmit={event => {
            event.preventDefault();
            if (codigo) void analisar(codigo);
          }}>
            <label htmlFor="csv-motor">Motor do CSV
              <select id="csv-motor" value={codigo} onChange={event => setCodigo(event.target.value)}>
                <option value="">Selecione um motor</option>
                {modelo.motores_periodo_teste.map(motor => <option key={motor}>{motor}</option>)}
              </select>
            </label>
            <button className="primary" disabled={!codigo || ocupado}>Analisar período de teste</button>
          </form>
        </>}
        {ocupado && <p className="muted" role="status">Consultando análise…</p>}
        {erroAnalise && <p className="error" role="alert">{erroAnalise}</p>}
        {analise && <div className="analysis-summary" role="status">
          <h3>{analise.codigo_motor} · {analise.fonte === 'csv_teste' ? 'Período de teste do CSV' : 'PostgreSQL'}</h3>
          <p>{analise.total_sinalizadas} de {analise.total_classificadas} medições classificadas foram sinalizadas.
            {analise.total_classificadas < analise.total_medicoes && ` ${analise.total_medicoes - analise.total_classificadas} sem sensores disponíveis.`}
            {' '}Limiar de sinalização de {percentual.format(analise.limiar)}.</p>
        </div>}
      </div>
      {analise && <div className="table-wrapper analysis-table"><table>
        <thead><tr><th>Medição (UTC)</th><th>Pontuação de falha</th><th>Classificação</th>
          <th>Sensores</th>{analise.fonte === 'csv_teste' && <th>Falha registrada</th>}</tr></thead>
        <tbody>{[...analise.resultados].reverse().map((medicao, i) => <tr key={i}>
          <td>{dataUtc.format(new Date(medicao.data_hora))}</td>
          <td>{medicao.pontuacao_falha === null ? '—' : percentual.format(medicao.pontuacao_falha)}</td>
          <td>{medicao.falha_prevista === null ? 'Indisponível' : medicao.falha_prevista ? 'Falha sinalizada' : 'Sem sinalização'}</td>
          <td>{medicao.sensores_informados} de 5</td>
          {analise.fonte === 'csv_teste' && <td>{medicao.falha_registrada ? 'Sim' : 'Não'}</td>}
        </tr>)}</tbody>
      </table></div>}
    </section>
  </>;
}
