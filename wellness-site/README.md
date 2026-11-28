# 웰니스 데이터 노트

공공데이터로 식품 영양성분 비교, 운동 소모 열량, 기초대사량 계산기를 제공하는 정적 사이트. 설계와 수익 전략은 [docs/DESIGN.md](docs/DESIGN.md), Claude Code 작업 안내는 [CLAUDE.md](CLAUDE.md)를 보세요.

## 노트북에서 시작하기

필요한 것: Node.js 22.12 이상, Claude Code

```bash
git clone https://github.com/SANGJIN-YU/Workout.git
cd Workout
git checkout claude/wellness-site-mvp   # main 에 병합되기 전이라면
cd wellness-site
npm install
npm run dev        # http://localhost:4321 에서 확인
claude             # Claude Code 실행 → CLAUDE.md 를 읽고 이어서 작업
```

지금은 샘플 데이터(실제 값 아님)로 동작합니다. 화면 위에 노란 배너가 보이고, 검색엔진 노출이 차단(noindex)되어 있습니다.

## 실제 데이터 연결

1. [공공데이터포털](https://www.data.go.kr)에서 "식품의약품안전처_식품영양성분DB정보"를 활용 신청합니다.
2. `.env.example` 을 `.env` 로 복사하고 `MFDS_API_KEY` 에 인증키(Decoding)를 넣습니다.
3. `npm run fetch:foods -- --inspect` 로 응답 필드를 확인하고 `scripts/mfds-config.mjs` 를 맞춥니다.
4. `npm run fetch:foods` → `npm run validate`

## 공개 배포 순서 (Cloudflare Pages)

배포는 GitHub Actions 가 `wrangler pages deploy` 로 합니다. Cloudflare 대시보드의 Git 연동 빌드는 쓰지 않습니다 (운영 검증 단계를 건너뛰게 되므로).

**배포가 막히는 조건**: `npm run validate -- --production` 이 실패하면 배포 단계가 실행되지 않습니다. 샘플 데이터, `verified: false` 인 MET 값, 실제 도메인이 아닌 `SITE_URL` 이 있으면 실패합니다. 먼저 위의 "실제 데이터 연결"과 `data/exercises.json` 확인을 끝내세요.

1. **도메인 구매**: 가비아, Cloudflare Registrar 등. Cloudflare 에서 사면 DNS 연결이 가장 간단합니다.
2. **Cloudflare Pages 프로젝트 만들기**: 대시보드 → Workers & Pages → Create → Pages → **Direct Upload** 선택 → 프로젝트 이름 입력 (예: `wellness-notes`). 파일은 올리지 않고 만들기만 해도 됩니다. 프로덕션 브랜치는 `main`.
3. **API 토큰 만들기**: My Profile → API Tokens → Create Token → "Custom token", 권한 `Account › Cloudflare Pages › Edit`. 계정 ID 는 대시보드 오른쪽 아래(또는 Workers & Pages 개요)에서 복사합니다.
4. **GitHub 에 값 넣기**: 저장소 Settings → Secrets and variables → Actions
   - Secrets: `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `MFDS_API_KEY`
   - Variables: `CF_PAGES_PROJECT` (2번 이름), `SITE_URL` (예: `https://내도메인.kr`, 끝에 `/` 없이)
5. **main 에 병합** → Actions 탭에서 `wellness-site` 워크플로가 초록색인지 확인. 수동 실행은 Actions → wellness-site → Run workflow.
6. **도메인 연결**: Pages 프로젝트 → Custom domains → 도메인 추가. `*.pages.dev` 주소로 먼저 열리는지 확인한 뒤 연결하세요.
7. **확인**: `https://내도메인/robots.txt` 에 `Allow: /` 와 `Sitemap:` 줄이 있는지, 페이지 소스에 `noindex` 가 없는지, 노란 샘플 배너가 없는지.
8. **검색엔진 등록**
   - [Google Search Console](https://search.google.com/search-console): URL 접두어 방식으로 추가 → "HTML 태그" 확인 방법의 `content` 값을 Variables `PUBLIC_GOOGLE_SITE_VERIFICATION` 에 넣고 워크플로 재실행 → 확인 → Sitemaps 에 `sitemap-index.xml` 제출
   - [네이버 서치어드바이저](https://searchadvisor.naver.com): 같은 방식으로 `PUBLIC_NAVER_SITE_VERIFICATION` → 요청 → 사이트맵 제출
9. **(나중에) 애드센스**: 승인 후 Variables `PUBLIC_ADSENSE_CLIENT` 에 `ca-pub-...` 를 넣고 워크플로 재실행.

### 배포 관련 파일

| 파일 | 역할 |
|---|---|
| `astro.config.mjs` | `SITE_URL` 로 canonical·sitemap 주소 결정 |
| `src/pages/robots.txt.ts` | 실제 데이터면 전체 허용 + sitemap 주소, 샘플이면 전체 차단 |
| `@astrojs/sitemap` | 빌드 시 `sitemap-index.xml` 생성 (404 제외) |
| `src/layouts/Base.astro` | title, description, canonical, Open Graph, 소유 확인 메타 태그 |
| `src/pages/404.astro` | Cloudflare Pages 가 없는 주소에 자동으로 보여 주는 페이지 (noindex) |
| `public/_headers` | 보안 헤더, `/_astro/*` 장기 캐시 |

## 주간 루틴 (약 30분)

```bash
git pull
npm run commentary -- --limit 20   # Claude Code 로 해설문 생성 + 자동 검사
npm run review                     # 하나씩 읽고 승인(y) / 삭제(n)
npm run validate
git add content && git commit -m "해설문 추가" && git push
```

## 매일 자동으로 일어나는 일

`.github/workflows/wellness-site.yml` (AI 사용 안 함)

식약처 데이터 수집 → 테스트·검증 → 변경분 커밋 → 빌드 → 운영 검증 → Cloudflare Pages 배포

필요한 Secrets/Variables 목록은 워크플로 파일 상단에 있습니다. 설정 전에는 수집·배포 단계가 자동으로 건너뜁니다.
