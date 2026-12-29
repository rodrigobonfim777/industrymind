import axios from 'axios';
export interface Empresa {id:number; nome:string|null; setor:string|null; cidade:string|null}
export type Cadastro = Record<'nome'|'setor'|'cidade',string>;
const client = axios.create({baseURL:'/',timeout:15000});

export async function listar():Promise<Empresa[]> {
 const {data} = await client.get<unknown>('empresas');
 if(!Array.isArray(data)) throw new Error('Resposta inesperada da API.');
 return data.map((row:unknown) => {
  if(!Array.isArray(row)||row.length!==4||!Number.isInteger(row[0])||row.slice(1).some(v=>v!==null&&typeof v!=='string')) throw new Error('Registro inválido retornado pela API.');
  return {id:row[0],nome:row[1],setor:row[2],cidade:row[3]};
 });
}

export async function salvar(values:Cadastro,id?:number){
 const {data}=id===undefined?await client.post('empresas',values):await client.put(`empresas/${id}`,values);
 if(!Number.isInteger(data?.id)) throw new Error(data?.mensagem||'Operação não confirmada.');
}

export async function excluir(id:number){
 const {data}=await client.delete(`empresas/${id}`);
 if(!Number.isInteger(data?.id)) throw new Error(data?.mensagem||'Exclusão não confirmada.');
}

export function mensagem(error:unknown):string {
 if(axios.isAxiosError(error) && typeof error.response?.data?.detail === 'string') return error.response.data.detail;
 if(axios.isAxiosError(error)) return error.response?.status===422?'Revise os campos informados.':'Não foi possível concluir a operação. Verifique a conexão com a API e tente novamente.';
 return error instanceof Error?error.message:'Ocorreu um erro inesperado.';
}
export type Motor = [id: number, empresaId: number, codigo: string];

export interface Modelo {
  total_csv: number;
  falhas_csv: number;
  motores_csv: number;
  motores_periodo_teste: string[];
  teste: { medicoes: number; falhas: number };
  metricas: { precisao_media: number; precisao_media_referencia: number; sensibilidade: number };
}

export interface Analise {
  id: string;
  codigo_motor: string;
  fonte: 'csv_teste' | 'postgresql';
  total_medicoes: number;
  total_classificadas: number;
  total_sinalizadas: number;
  limiar: number;
  resultados: {
    data_hora: string;
    pontuacao_falha: number | null;
    falha_prevista: boolean | null;
    falha_registrada: boolean | null;
    sensores_informados: number;
  }[];
}

export async function listarMotores() {
  return (await client.get<Motor[]>('motores')).data;
}

export async function consultarModelo() {
  return (await client.get<Modelo>('modelo')).data;
}

export async function executarAnalise(alvo: string | number) {
  const rota = typeof alvo === 'number' ? `motores/${alvo}/analises` : 'analises';
  const corpo = typeof alvo === 'string' ? {codigo_motor: alvo} : undefined;
  return (await client.post<Analise>(rota, corpo)).data;
}

export async function consultarAnalise(id: string) {
  return (await client.get<Analise>(`analises/${encodeURIComponent(id)}`)).data;
}
