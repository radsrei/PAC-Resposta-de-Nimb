// Conteúdo do pop-up "Agradecimentos" (tela Minha conta).
// Cada seção tem um título, um subtítulo opcional e a lista de nomes.
// Para incluir alguém, basta acrescentar o nome na lista da seção; para um novo grupo, uma nova seção.

export interface AcknowledgmentSection {
  title: string;
  subtitle?: string;
  names: string[];
}

export const ACKNOWLEDGMENTS_INTRO =
  'Nimb agradece a todos que rolaram os dados ao nosso lado na criação deste projeto.';

export const ACKNOWLEDGMENTS: AcknowledgmentSection[] = [
  {
    title: 'Equipe de Desenvolvimento',
    subtitle: 'Desenvolvimento, pesquisa e documentação',
    names: ['Rafael dos Santos Pereira', 'Claude', 'Chat GPT', 'Gemini'],
  },
  {
    title: 'Editora Jambô',
    subtitle: 'Idealizadores do Sistema Tormenta20 e Equipe Editora Jambô',
    names: ['Guilherme Dei Svaldi', 'J.M. Trevisan', 'Leonel Caldela',
            'Marcelo Cassaro', 'Rafael Dei Svaldi','Rogerio Saladino', 
            'Equipe Jambô'],
  },
  {
    title: 'Orientação e Ajuda',
    subtitle: 'Professores, Colegas de PAC',
    names: ['Prof. Diogo','Prof. Darú','Prof. Claudinei','Prof. Camargo',
            'Bruno Pereira', 'Bruno Franzoli','Fernando', 'Ramires'],
  },
  {
    title: 'Beta Testers',
    subtitle: 'Quem viu, julgou, reclamou e queimou Tibares e Tokens, mas no final ajudou muito',
    names: ['Cenora','Remo','Ícaro','Maísa',
            'João Sousa', 'Breno Almeida','Vinicius Zanatta'],
  },
  {
    title: 'Minha Família',
    subtitle: 'Quem me apoiou e me incentivou a continuar, mesmo cansado',
    names: ['Francisco','Beatrícia','Lucas','Jasmine'],
  },
  {
    title: 'Amigos queridos',
    subtitle: 'Quem esteve presente de alguma maneira durante essa jornada',
    names: [],
  },
];
