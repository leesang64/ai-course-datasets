# 셀 실행과 실제 결과 그림을 포함한 노트북

2026년 12월 1일 검증. ipykernel의 프로세스 내부 커널로 각 셀을 순서대로 실행하고 메시지·실행 번호·출력을 수신했습니다. 별도 커널 프로세스, 브라우저, Windows 실행은 검증하지 않았습니다. 이 노트북은 기존 실습에 마지막 결과 그림 표시 셀만 추가한 버전입니다. 프로그램 성능 개선 실험으로 세지 않습니다. 모든 입력과 전체 계산 코드는 각 노트북 안에 포함됩니다.

- 7장 14절: ch07/metric_averages.ipynb. 클래스 불균형 입력 6개로 micro·macro·weighted F1을 비교합니다. 여섯 셀을 순서대로 실행합니다.
- 12장 14절: ch12/tiny_bigram.ipynb. 직접 작성한 문장 8개로 다음 토큰 학습과 생성을 확인합니다. 일곱 셀을 순서대로 실행합니다. 대규모 언어 모델 검증이나 새 문장 일반화 성능으로 해석하지 않습니다.

필요 도구: numpy, matplotlib, scikit-learn 및 Jupyter의 IPython입니다. 각 노트북이 있는 폴더를 작업 폴더로 사용하세요. 마지막 셀은 앞 셀에서 생성한 results 폴더의 PNG를 표시하며 출력 PNG는 400dpi입니다. 글자와 선의 편집에는 기존 SVG를 사용하세요.

기존 전체 Python 소스 주소는 다음과 같습니다. 동일 SHA-256 소스를 중복 업로드하지 않습니다.

https://github.com/leesang64/ai-course-datasets/blob/b1582655b86639846472dd4d5c1c9fa2d3b23c09/textbook_extensions/20261201/ch07/sec_14/metric_averages.py

https://github.com/leesang64/ai-course-datasets/blob/b1582655b86639846472dd4d5c1c9fa2d3b23c09/textbook_extensions/20261201/ch12/sec_14/tiny_bigram.py

자료는 공개 승인된 기존 교육용 코드·자체 문장·계산 결과입니다. 기존 권리를 유지하며 별도 오픈소스 라이선스를 임의로 부여하지 않습니다. 미공개 원고·개인정보·인증정보는 포함하지 않습니다.
