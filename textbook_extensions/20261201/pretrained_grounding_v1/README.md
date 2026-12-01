# 12장 사전학습 생성과 검색 근거 응답 비교

아홉 코드 셀을 위에서 아래로 실행합니다. 전체 Python 소스와 실제 내부 커널 실행 노트북을 제공합니다. 입력 문서·질문은 직접 작성한 가상의 영어 수업 규정입니다. 실제 기관 규정·개인정보·실제 비밀번호가 아닙니다. 영어를 선택한 이유는 작은 CPU 모델과 간단한 단어 검색의 결과를 손으로 대조하기 위해서입니다.

모델은 google/flan-t5-small, 고정 revision 0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab이며 공식 카드의 라이선스는 Apache 2.0입니다. 이 저장소에는 가중치를 재배포하지 않습니다. model_reference.json에 공식 고정 다운로드 주소·바이트 수·실제 SHA-256을 기록했습니다. 첫 실행에는 인터넷과 약 308MB 가중치 저장 공간이 필요합니다. 전체 환경·전이 학습이나 GPU 검증을 뜻하지 않습니다.

별도 가상환경에서 CPU PyTorch를 설치한 뒤 requirements.txt를 설치합니다.

    python -m pip install torch==2.9.1+cpu --index-url https://download.pytorch.org/whl/cpu
    python -m pip install -r requirements.txt

documents.json과 cases.json을 노트북과 같은 폴더에 두세요. model_cache에 고정 모델을 내려받은 후 로컬 파일로 추론합니다. trust_remote_code=False를 사용하며 사용자 코드 다운로드는 허용하지 않습니다. CPU에 두 스레드를 사용하고 학습하지 않습니다. 실제 결과 JSON·PNG 600dpi·SVG는 results에 저장됩니다.

첫 고정 비교는 검색 없는 응답과 문서 ID를 포함한 근거 응답입니다. Q1은 정확한 문서를 검색했지만 실제 생성 응답은 시각 대신 [D1]이었습니다. 이를 보존한 뒤 근거 앞 ID 표식만 제거하는 단일 변경 비교를 수행했습니다. Q1은 18:30으로 바뀌고 Q2는 9 days로 유지됐습니다. 원래 두 질문의 예상 문자열 포함 개수는 검색 없음 0, ID 포함 근거 1, ID 제외 근거 2였습니다. 이 두 사례의 현상이며 일반 정확도·성능 우수성으로 해석하지 않습니다.

근거가 없는 Q3는 검색 점수 0으로 기준 0.1에 못 미쳐 프로그램이 NOT_FOUND를 반환합니다. 이 경로는 모델을 호출하지 않으며 모델의 자발적 거절이 아닙니다. source_id는 프로그램이 기록한 출처 메타데이터이며 답변의 사실성 증명이 아닙니다. 0.1은 교육용 고정값이고 확률이나 보정된 신뢰도가 아닙니다.

처음 고정 비교의 8셀과 단일 표식 비교 셀을 합친 최종 9셀을 내부 ipykernel에서 순서대로 검증했습니다. 별도 커널 프로세스·브라우저·Windows·GPU 재현은 미검증입니다. 최초 비교 원문과 실패는 별도 비공개 작업 원장에도 보존했으며 성공한 응답으로 덮어 숨기지 않았습니다. 같은 초기 조건의 원래 응답은 최종 통합 실행에서도 동일했습니다.

공식 모델 카드 https://huggingface.co/google/flan-t5-small/tree/0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab

공식 사용 안내 https://huggingface.co/docs/transformers/model_doc/flan-t5

원래 모델 권리와 사용자 교육용 원고 권리를 유지하며 별도 오픈소스 라이선스를 임의로 부여하지 않습니다. 모델 가중치·미공개 교재 원고·인증정보는 포함하지 않습니다.
