# 6장 잔차 그림의 눈금 가독성 보완

기존 공개 교육용 잔차 SVG의 가로축 눈금을 9개에서 5개로 줄였습니다. 남긴 눈금은 50000, 150000, 250000, 350000, 450000입니다. 산점 180개의 좌표·스타일, 축 범위, 잔차 0 기준선, 데이터 축척과 나머지 SVG 내용은 모두 보존했습니다. 모델 재학습이나 성능 개선 결과가 아닙니다.

원본 SVG: https://github.com/leesang64/ai-course-datasets/blob/8821d32625f393c8e0c4f4cce0df3ccc01cf145a/textbook_extensions/20261016/ch06/body/results/sec_07_main/ch06_residual_plot.svg

실제 코드: https://github.com/leesang64/ai-course-datasets/blob/8821d32625f393c8e0c4f4cce0df3ccc01cf145a/textbook_extensions/20261016/ch06/body/sec_07_main.py

원래 실습의 main_housing.csv, test_size=0.2, random_state=42, Ridge 예측값과 실제값−예측값의 잔차를 사용하는 그림입니다. 이번에는 데이터를 다시 생성하거나 모델을 재적합하지 않았습니다. 원본/수정 SVG의 180개 산점과 변경 대상 외 XML의 일치를 검증했습니다.

재현: Python의 lxml·Pillow와 Inkscape CLI가 필요합니다. 위 원본 SVG를 original.svg로 저장하고 다음을 실행합니다.

```bash
python fix_residual_ticks.py original.svg output
```

생성물은 편집 가능한 SVG, 3600×2400 PNG, 검증 JSON입니다. 6×4인치 삽입 시 PNG의 유효 해상도는 600dpi입니다. SVG의 글꼴은 DejaVu Sans이며 기존 영어 라벨을 보존했습니다. 최종 문서에서 그림 번호·캡션·본문 설명과 축 가독성을 별도로 검수해야 합니다.

기존 공개 교육용 그림·코드의 권리를 유지합니다. 미공개 전체 교재·개인정보·비밀정보는 포함하지 않습니다. PNG는 이번 공개 Git 커밋의 대상에 포함하지 않으며, SVG와 생성 코드로 재현합니다.
