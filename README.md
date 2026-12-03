# storyvideo

스토리를 넣으면 장면 단위로 나누고, 장면마다 AI 영상 클립과 나레이션을 만든 뒤 하나의 영상으로 이어 붙이는 자동화 파이프라인입니다.

```
story.txt
  → [Planner]       스토리 → 장면 목록 (나레이션, 영상 프롬프트, 길이)   Claude API 또는 오프라인 문장 분할
  → [ClipProvider]  장면별 영상 클립 생성                              현재: 자리표시자(단색 카드)
  → [Narrator]      장면별 나레이션 음성                               현재: 무음 (TTS 연결 가능)
  → [ffmpeg]        해상도/코덱/길이 통일 후 이어 붙이기 → out/video.mp4
```

## 설치

```bash
# ffmpeg 필요 (ffmpeg, ffprobe가 PATH에 있어야 함)
pip install -r requirements-dev.txt   # 테스트용 pytest만 필요, 런타임 의존성은 표준 라이브러리뿐
```

## 사용

```bash
# API 키 없이 전체 흐름 확인 (문장 단위 장면 분할 + 자리표시자 영상)
python -m storyvideo run story.txt --planner sentence -o out/video.mp4

# Claude로 장면 분할 (ANTHROPIC_API_KEY 필요, 모델은 STORYVIDEO_PLANNER_MODEL로 변경 가능)
export ANTHROPIC_API_KEY=...
python -m storyvideo run story.txt -o out/video.mp4

# 스토리를 표준입력으로
cat story.txt | python -m storyvideo run - -o out/video.mp4
```

중간 실패 시 `out/work/`에 장면별 결과가 캐시되므로, 같은 `--work-dir`로 다시 실행하면 완료된 장면은 건너뜁니다.

## 실제 AI 영상 서비스 연결

`storyvideo/providers.py`의 `ClipProvider`를 구현하면 됩니다.

```python
class MyVideoProvider:
    def render(self, scene: Scene, out: Path) -> Path:
        # scene.visual_prompt 로 영상 생성 API 호출 → 완료까지 폴링 → 결과 파일을 out 에 저장
        ...
        return out
```

`build_video(..., clip_provider=MyVideoProvider(), ...)`로 넘기거나 `__main__.py`의 기본 제공자를 교체하세요. 길이가 장면 길이와 달라도 파이프라인이 자르거나 반복해서 맞춥니다. 나레이션은 `Narrator`를 같은 방식으로 구현하면 됩니다(TTS API 호출 후 wav/mp3 저장).

## 테스트

```bash
python -m pytest -q
```

## 구조

- `storyvideo/models.py` — `Scene` 데이터 모델
- `storyvideo/planner.py` — 스토리 → 장면 (Claude / 문장 분할)
- `storyvideo/providers.py` — 영상·나레이션 생성 인터페이스와 기본 구현
- `storyvideo/ffmpeg.py` — ffmpeg 래퍼 (정규화, 연결, 길이 확인)
- `storyvideo/pipeline.py` — 전체 흐름과 캐시
- `storyvideo/__main__.py` — CLI
