# Termos de uso e privacidade com aceite (LGPD) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Usuário logado do Painel só usa o sistema (e só é gravado pelo OpenReplay) depois de aceitar a versão atual dos termos, com o aceite registrado no backend.

**Architecture:** Backend Django guarda versão+data do aceite no `User`, expõe `termos_aceitos` no `users/<id>` da própria pessoa e um `POST users/aceitar-termos/`. Front Vue/Vuetify mostra uma janela bloqueante enquanto `termos_aceitos` não for `true`, tem páginas públicas `/termos` e `/privacidade`, e só chama `__metricasUsuario(id)` após o aceite.

**Tech Stack:** Django + DRF (repo `fabricaPainel_backEnd`), Vue 3 + Vuetify + Pinia + unplugin-vue-router (repo `fabricaPainel_frontEnd`).

**Spec:** `docs/superpowers/specs/2026-12-08-termos-lgpd-design.md`

## Global Constraints
- Versão atual: `settings.TERMOS_VERSAO = "2026-12"`.
- Campos: `User.termos_versao` (CharField max 20, null/blank) e `User.termos_aceitos_em` (DateTimeField, null/blank).
- A janela de aceite NÃO menciona gravação/registro de navegação (isso fica só nos termos).
- Textos em português; contato do encarregado como `[preencher]`.
- Testes backend: `python src/manage.py test --noinput core/user/infra/user_django_app/tests -t .` (raiz do repo).
- Front: `npm run build` (inclui `vue-tsc --noEmit`) tem que passar.

## Review Focus
- Usuário logado com `state_user` antigo no localStorage (sem `termos_aceitos`): tem que ver a janela (undefined = não aceitou). Coberto na Task 3 (teste manual 1).
- Versão nova dos termos: quem aceitou a antiga volta a ver a janela no próximo carregamento (App força `refreshUser(true)`). Task 1 `test_termos_versao_antiga_nao_conta` + Task 3 manual 2.
- Outro usuário vendo meu perfil (`users/<meu id>`) não pode ver meu `termos_aceitos`. Task 1 `test_termos_aceitos_so_para_a_propria_pessoa`.
- `POST aceitar-termos` sem login → 401/403, sem gravar nada. Task 1 `test_aceitar_termos_exige_login`.
- Páginas `/termos` e `/privacidade` abrem deslogado e não exibem a janela. Task 3 manual 3.

---

### Task 1: Backend — campos, endpoint e serializer

**Files:**
- Modify: `src/core/user/infra/user_django_app/models.py` (User: 2 campos)
- Create: migração `0018_user_termos.py` (via `makemigrations`)
- Modify: `src/django_project/settings.py` (`TERMOS_VERSAO`)
- Modify: `src/core/user/infra/user_django_app/serializers.py` (`UserRetrieveSerializer.to_representation`)
- Modify: `src/core/user/infra/user_django_app/views.py` (`UserViewSet` ganha action)
- Modify: `src/core/user/infra/user_django_app/admin.py` (campos em fieldset "Termos (LGPD)", só leitura)
- Test: `src/core/user/infra/user_django_app/tests/test_termos.py`

**Interfaces:**
- Produces: `GET api/users/<id>/` (própria pessoa) inclui `"termos_aceitos": bool`; `POST api/users/aceitar-termos/` → `200 {"termos_aceitos": true, "termos_versao": "2026-12"}`.

- [ ] **Step 1: Testes que falham** em `test_termos.py` (`TestCase` + `APIClient`, usuários criados como em `test_access_control.py`):
  - `test_termos_aceitos_falso_por_padrao`: aluno autenticado, `GET /api/users/<id>/` → `termos_aceitos is False`.
  - `test_aceitar_termos_grava_versao_e_data`: `POST /api/users/aceitar-termos/` → 200, `termos_aceitos True`; no banco `termos_versao == settings.TERMOS_VERSAO` e `termos_aceitos_em` não nulo; `GET` seguinte → `True`.
  - `test_termos_versao_antiga_nao_conta`: `termos_versao="2025-01"` → `GET` dá `False`.
  - `test_termos_aceitos_so_para_a_propria_pessoa`: admin lendo `users/<id do aluno>` → chave `termos_aceitos` ausente.
  - `test_aceitar_termos_exige_login`: sem credencial → 401 ou 403.
- [ ] **Step 2:** Rodar os testes → FAIL (campo/rota inexistente).
- [ ] **Step 3:** Implementar. Action `@action(detail=False, methods=["post"], url_path="aceitar-termos", permission_classes=[IsAuthenticated])`; atualiza com `User.objects.filter(id=...).update(...)` e `timezone.now()`. No serializer, `termos_aceitos` só entra quando `viewer.id == instance.id`.
- [ ] **Step 4:** `makemigrations user` (conferir que só gera os 2 campos) e rodar a suíte do app user inteira → PASS.
- [ ] **Step 5:** Commit `feat(user): registra aceite dos termos de uso (LGPD)`.

### Task 2: Front — páginas públicas `/termos` e `/privacidade`

**Files:**
- Create: `src/pages/termos.vue`, `src/pages/privacidade.vue` (sem layout de painel; mesmo estilo/estrutura simples de seções)
- Modify: `src/components/layout/LayoutDefault.vue` e `LayoutPanel.vue` (links no `<footer>`)
- Modify: `src/pages/auth/login/index.vue` (linha "Ao entrar, você concorda com os Termos de uso e a Política de privacidade" com links)

**Conteúdo fixado pelo spec (redigir em linguagem simples):** controlador IFC Campus Araquari; Fábrica de Software (programa de pesquisa e extensão) opera o sistema; dados coletados (cadastro: nome, e-mail, matrícula, tipo; dados de trabalhos/equipes); finalidade (gestão das edições, trabalhos, avaliações e certificados); métricas de uso (Matomo) e registro da navegação de usuários logados (OpenReplay: cliques/telas para achar erros, senhas e dados pessoais ocultos, gravações apagadas em 2 dias); compartilhamento (não vende; só equipe da Fábrica/IFC); direitos do titular (LGPD art. 18) e contato `[preencher]`; versão "2026-12" e data.

- [ ] **Step 1:** Criar as páginas e links.
- [ ] **Step 2:** `npm run build` → sucesso. Commit `feat: termos de uso e política de privacidade`.

### Task 3: Front — janela de aceite e gravação só após aceite

**Files:**
- Create: `src/components/TermosAceite.vue`
- Modify: `src/services/auth.ts` (`aceitarTermos(): Promise<{termos_aceitos: boolean}>` → `POST users/aceitar-termos/`)
- Modify: `src/stores/auth.ts` (tipo do user ganha `termos_aceitos?: boolean`; `aceitarTermos()` chama o serviço e põe `state.value.user.termos_aceitos = true`; watch do `__metricasUsuario` passa a observar `[id, termos_aceitos]` e só manda o id se `termos_aceitos === true`, senão `null`)
- Modify: `src/App.vue` (renderiza `<TermosAceite />`; após `authStore.checkAuth()`, `authStore.refreshUser(true)`)

**Comportamento:** `v-dialog persistent` visível quando `isLogged && user.termos_aceitos !== true && route.path não começa com /termos nem /privacidade`. Texto: "Para continuar usando o Painel, leia e aceite os termos." + links (abrem em nova aba) + `v-checkbox` "Li e aceito" + botões "Sair" (`logout()`) e "Continuar" (desabilitado sem checkbox; erro → toast "Não foi possível registrar o aceite. Tente de novo.").

- [ ] **Step 1:** Implementar serviço, store, componente e App.
- [ ] **Step 2:** `npm run build` → sucesso.
- [ ] **Step 3:** Teste manual com backend local (`npm run dev` + backend da Task 1):
  1. Logar com usuário sem aceite → janela aparece; "Continuar" desabilitado até marcar; aceitar → some e não volta ao recarregar; `window.__metricasUsuario` só é chamado após aceitar.
  2. No banco, trocar `termos_versao` para `"2025-01"` e recarregar → janela volta.
  3. Deslogado, abrir `/termos` e `/privacidade` → abrem, sem janela. Logado sem aceite, links da janela abrem a página sem a janela por cima.
  4. "Sair" → deslogado e na home.
- [ ] **Step 4:** Commit `feat: aceite obrigatório dos termos e gravação só após aceite`.

### Task 4: PRs
- [ ] Backend: PR `feat/termos-lgpd` → `main` (deploy roda migração).
- [ ] Front: PR `feat/termos-lgpd` → `main`. Ordem de merge: backend primeiro (o front sem o backend mostraria a janela e falharia ao aceitar).
