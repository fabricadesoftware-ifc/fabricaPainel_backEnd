# Termos de uso e privacidade com aceite registrado (LGPD) — Painel

## Por quê
O OpenReplay (sessoes.fabricadesoftware.ifc.edu.br) grava a navegação de usuários logados do Painel.
A base para isso é o aceite dos termos de uso e da política de privacidade, que precisa ficar
registrado (quem, quando, qual versão). Hoje não há termos nem aceite, e a gravação começa no login.
A Fábrica de Software é programa de pesquisa e extensão do IFC Campus Araquari; o monitoramento já
existia antes e está sendo retomado, então o texto não passa por aprovação do campus (decisão do Jonatas).

## Metas
- Páginas públicas `/termos` e `/privacidade` no front, com links no rodapé e na tela de login.
- Aceite obrigatório: janela bloqueante para quem está logado e não aceitou a versão atual.
- Aceite registrado no backend (`termos_versao`, `termos_aceitos_em`) e visível no admin.
- Gravação do OpenReplay só depois do aceite.

## Não metas
- Deslogar todos (a janela cobre quem já está logado).
- Histologia e Fabroku (depois, mesmo molde).

## Abordagens
1. **Aceite registrado no backend + janela no front (escolhida).** Prova do aceite, versão do texto, reaparece quando o texto mudar.
2. Só termos no rodapé, sem aceite: não prova consentimento.
3. Expirar tokens e aceitar no login: re-login não prova aceite e derruba todo mundo sem necessidade.

## Design
- Backend: `User.termos_versao` (CharField, null) e `User.termos_aceitos_em` (DateTimeField, null);
  `settings.TERMOS_VERSAO = "2026-12"`; `users/me` devolve `termos_aceitos` (bool = versão do usuário == atual);
  `POST api/users/aceitar-termos/` (autenticado) grava versão atual + agora; campos no admin (só leitura).
- Front: páginas `/termos` e `/privacidade` (layout público); componente de aceite em `App.vue`
  (texto curto, links, checkbox "Li e aceito", "Sair" = logout, "Continuar" só com checkbox);
  a janela NÃO fala de gravação (isso fica nos termos). `__metricasUsuario(id)` só com `termos_aceitos`.
- Texto: controlador IFC Campus Araquari; Fábrica de Software (programa de pesquisa e extensão) opera o sistema;
  dados coletados, finalidade, gravação de navegação (só logados, 2 dias, sem senhas/dados pessoais),
  Matomo, direitos do titular (art. 18), contato. Contato: fabricadesoftware.araquari@ifc.edu.br (o mesmo da página de suporte).
