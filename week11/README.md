# Week 11 — Plant Mood

**Week 11: final-project proposal, prototype and documentation · 11주차: 기말 프로젝트 제안서, 프로토타입, 문서 · November 30, 2026**

> **Note:** The experiment has not been run yet and the program is not built yet. The moisture is simulated. The Week 10 version of this proposal is in [week10](../week10/README.md); the full project and its decision history are in my [final-project repository](https://github.com/jnam-sva/my-final).
>
> **메모:** 실험은 아직 진행하지 못했고, 프로그램도 아직 만들지 않았습니다. 수분은 시뮬레이션입니다. 10주차 제안서는 [week10](../week10/README.md)에 있고, 전체 프로젝트와 결정의 흐름은 [기말 프로젝트 저장소](https://github.com/jnam-sva/my-final)에 있습니다.

[English](#english) · [한국어](#한국어)

---

## English

### Idea

A plant that speaks its mood as the soil dries or gets wet. The plant says **a short line** out loud, for example "I'm a little thirsty." A browser screen shows a short guide and a plant visual that changes with its state; the moisture is simulated. (The light-and-sound pot and the real sensor are my Physical Computing project.)

- **For:** people who forget to water their plants, or water them too often
- **Core experience:** the plant dries → it says "I'm thirsty" → I press the watering-can button → it says "Thank you"

### Scope

- **Must:** run the experiment below; one Python program that goes from the buttons on the screen to a spoken line (macOS `say` voice)
- **Should:** add emotion to the voice for each state with a TTS model (Chatterbox)
- **Nice:** the plant remembers its history: the longer it goes without water, the more upset it gets
- **Stopping point:** all four states produce a spoken line with nothing invented
- **Cut:** if the model invents things in the experiment, the plant speaks only lines I wrote in advance
- **Where it runs:** my laptop (the browser page, Python with the simulated moisture and state logic, the LLM in LM Studio, the voice), while someone uses it
- **System map:** buttons in the browser → Python (simulated moisture, state logic, asks the model, checks the line) → local model → Python → voice, and the state back to the plant visual in the browser.
- **Data:**
  - The only data is the state, moisture (%), and time since the state began.
  - In stage 3 (history), a moisture record and the days since the last watering are added.
  - No information about people is used.

### System map

![System map: Person, Browser, Python, LM Studio, all on my laptop](images/system-map.svg)

### Small experiment

- **Question:** Given only the facts I provide, can a small local model say a line as the plant without inventing anything?
- **Setup:** LM Studio + Qwen2.5-1.5B-Instruct. A new chat for every try. In English.
- **Method:** give the facts (state, moisture, time in state) and rules for how the plant speaks: "Using only the facts below, say one sentence as the plant."
  - Six situations: the 4 ordinary states + moisture 0% + moisture missing
- **Prediction:** the model will sometimes invent things I did not give, like sunlight or dates.
- **Next decision:**
  - If it invents nothing → Python sends the state to the model automatically and speaks the model's line.
  - If it sometimes invents → Python checks each line and uses my prepared line when a check fails.
  - If it often invents → the plant speaks only my prepared lines, with no model.

### Result (to record after running)

| | Correct | Invented | Wrong for the state |
| --- | --- | --- | --- |
| Model line (/6) | | | |

- First replies, verbatim:
- What I learned / what is still unknown:
- Next decision:

### Handoff

- **Run (planned, not built yet):** start the LM Studio local server with Qwen2.5-1.5B-Instruct. Run the Python program and open the page it serves; press water and listen to the plant's line.
- **Credits:** Qwen2.5-1.5B-Instruct, LM Studio, macOS `say`, Chatterbox (planned). This plan was organised with Claude.
- **AI use:** I built the code with Claude Code. The state rules (49%, 83%) are the same as in my Physical Computing project. The states and how each should feel are my decisions.
- **Roles and support:** a solo project. I need a check of my LM Studio setup and one classmate to test with.
- **Privacy:** no camera or microphone; the model runs only on my laptop.
- **Accessibility:** the line is spoken; a person who cannot hear it can still see the plant's state in the visual, but not the line itself. Python also prints the line in the terminal as a minimal alternative.

---

## 한국어

### 아이디어

흙의 수분에 따라 기분을 말로 표현하는 식물입니다. 식물이 **한마디**를 소리 내어 말합니다. 예: "목이 조금 말라요." 브라우저 화면에는 짧은 안내와 상태에 따라 바뀌는 식물 비주얼이 보이며, 수분은 시뮬레이션입니다. (빛과 소리가 나는 화분과 실제 센서는 피지컬 컴퓨팅 프로젝트입니다.)

- **대상:** 물 주는 걸 잊거나 너무 자주 주는 사람
- **핵심 경험:** 식물이 마름 → "목이 말라요"라고 말함 → 물뿌리개 버튼을 누름 → "고마워요"라고 말함

### 범위

- **Must:** 아래 실험 실행, 화면의 버튼에서 음성 한마디까지 이어지는 Python 프로그램 하나 (macOS `say` 목소리)
- **Should:** TTS 모델(Chatterbox)로 상태별 목소리에 감정 넣기
- **Nice:** 식물이 히스토리를 기억함: 물을 못 받은 시간이 길수록 점점 감정이 격해짐
- **멈출 지점:** 4개 상태 모두 지어낸 말 없이 음성 한마디가 나올 때
- **뺄 것:** 실험에서 모델이 지어낸 말을 하면, 식물은 내가 미리 쓴 문장만 말합니다.
- **어디서 실행되나:** 내 노트북(브라우저 페이지, 시뮬레이션 수분과 상태 판단을 하는 Python, LM Studio의 LLM, 목소리), 사람이 사용하는 동안
- **시스템 지도:** 브라우저의 버튼 → Python(시뮬레이션 수분, 상태 판단, 모델에 묻기, 문장 검사) → 로컬 모델 → Python → 음성, 그리고 상태는 다시 브라우저의 식물 비주얼로.
- **데이터:**
  - 다루는 데이터는 상태, 수분(%), 그 상태가 된 뒤 지난 시간뿐입니다.
  - 3단계(히스토리)에서는 수분 기록과 마지막으로 물을 준 뒤 지난 날짜가 더해집니다.
  - 사람에 대한 정보는 다루지 않습니다.

### 시스템 지도

![시스템 지도: 사람, 브라우저, Python, LM Studio, 모두 내 노트북](images/system-map.svg)

### 작은 실험

- **질문:** 작은 로컬 모델이 내가 준 사실만 보고, 지어내지 않고 식물의 한마디를 할 수 있을까?
- **설정:** LM Studio + Qwen2.5-1.5B-Instruct. 시도마다 새 대화를 엽니다. 영어로 진행합니다.
- **방법:** 사실(상태, 수분, 지난 시간)과 식물이 말하는 규칙을 주고 묻습니다: "아래 사실만 사용해서 식물로서 한 문장으로 말해."
  - 상황 6가지: 보통 상태 4개 + 수분 0% + 수분 값 없음
- **예측:** 모델은 가끔 햇빛이나 날짜처럼 주지 않은 것을 지어낼 것이다.
- **다음 결정:**
  - 지어내지 않으면 → Python이 상태를 모델에 자동으로 보내고, 모델의 한마디를 말합니다.
  - 가끔 지어내면 → Python이 문장마다 검사하고, 검사에 걸리면 내가 미리 쓴 문장을 씁니다.
  - 자주 지어내면 → 모델 없이 내가 미리 쓴 문장만 말합니다.

### 결과 (실행 후 기록)

| | 맞음 | 지어냄 | 상태와 맞지 않음 |
| --- | --- | --- | --- |
| 모델 문장 (/6) | | | |

- 첫 응답 원문:
- 배운 것 / 아직 모르는 것:
- 다음 결정:

### 인계

- **실행 (계획, 아직 만들지 않음):** LM Studio에서 Qwen2.5-1.5B-Instruct로 로컬 서버를 켭니다. Python 프로그램을 실행하고 프로그램이 여는 페이지를 엽니다. 물을 주고 식물의 한마디를 들어 봅니다.
- **크레딧:** Qwen2.5-1.5B-Instruct, LM Studio, macOS `say`, Chatterbox(계획). 이 계획서는 Claude와 함께 정리했습니다.
- **AI 사용:** Claude Code로 코드를 만들었습니다. 상태 기준(49%, 83%)은 피지컬 컴퓨팅 프로젝트와 같습니다. 상태와 각 상태의 느낌은 제가 정했습니다.
- **역할과 지원:** 개인 프로젝트. LM Studio 설치 확인과 테스트할 동료 1명이 필요합니다.
- **개인정보:** 카메라와 마이크를 쓰지 않고, 모델은 내 노트북에서만 실행됩니다.
- **접근성:** 한마디는 음성으로 나옵니다. 소리를 들을 수 없는 사람도 식물 비주얼로 상태는 알 수 있지만, 한마디 자체는 알 수 없습니다. 최소한의 대안으로 Python이 같은 문장을 터미널에 출력합니다.
