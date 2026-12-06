# 사용한 오픈소스와 자료

| 항목 | 용도 | 출처 |
|---|---|---|
| Python | 게임 구현 언어, JSON·파일 처리·테스트·효과음 배열 | https://www.python.org/ |
| pygame-ce 2.5.8 | 창·입력·충돌 사각형·그림·음향 | https://pyga.me/ |
| pygame-ce 공식 문서 | 게임 루프와 Vector2 등 API 참고 | https://pyga.me/docs/ |
| MIT License | 프로젝트 소스 배포용 라이선스 | https://opensource.org/license/mit |

pygame-ce 2.5.8의 배포 메타데이터에는 LGPL v2.1이 명시되어 있습니다. 의존성은 requirements.txt로 설치하며 프로젝트 ZIP에 포함하지 않았습니다.

그림은 art.py의 Pygame 도형 코드로 만들고, 효과음은 audio.py에서 사인파를 합성합니다. 외부 게임에서 가져온 스프라이트·배경음악은 없습니다. 한글 글꼴은 실행 장치의 시스템 글꼴을 사용하며 글꼴 파일을 재배포하지 않습니다.

개발 과정에서 ChatGPT(Codex)를 설계·구현·디버깅·테스트·문서 작성에 활용했습니다. 구체적인 범위는 docs/DEVELOPMENT.md에 적었습니다.
