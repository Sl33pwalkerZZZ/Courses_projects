# Motion references — AI Courses / D8.0

Проверено 2026-12-04. Это исследование, не разрешение устанавливать пакеты, копировать компоненты или запускать skills. Действующая система — Obsidian/Frost/Aqua; учебные действия, focus и фактические статусы важнее декоративного движения.

## React Bits — Micro Interactions

[Каталог](https://reactbits.dev/c/micro) содержит интерактивные React-примеры: Status Mark, раскрываемые меню, подсказки, переключатели и feedback. [Status Mark](https://reactbits.dev/micro/status-mark) демонстрирует переход состояния к выполнению; сайт предлагает JS/TS и CSS/Tailwind варианты. [Установка](https://reactbits.dev/get-started/installation) — получение исходников через registry/CLI либо ручное копирование с зависимостями конкретного компонента. Это не одна обязательная runtime-библиотека.

Отдельный [Pro](https://reactbits.dev/pro) предлагает платные компоненты, блоки, templates и Agent Kit. Нельзя переносить условия открытого repository на Pro автоматически. Наличие Agent Kit не требует ставить его в этот проект.

**Лицензия CONFIRMED для текущего основного repository:** [LICENSE.md](https://github.com/DavidHDev/react-bits/blob/main/LICENSE.md) — MIT **с Commons Clause**, не чистая MIT. Разрешается использование в приложениях, включая коммерческие, с сохранением copyright/license notice; предусмотрены ограничения продажи/сублицензирования/распространения самих компонентов и tools, отдельно оговорены exports. Перед заимствованием зафиксировать commit, точный файл, notices и применимые условия. Условия любого конкретного Pro asset здесь **NOT VERIFIED**. Исходники в AI Courses не копировались.

**Пригодность, наша оценка:** форма Status Mark может вдохновить существующий saving/saved feedback, но не подменять реальный статус. Для проекта без Tailwind предпочтительна собственная маленькая CSS/SVG/Motion реализация. Точный dependency tree отдельного компонента **NOT VERIFIED**; не добавлять shadcn, Tailwind, GSAP или 3D engine лишь ради registry-примера. Drag/hold/shred/squish эффекты не подходят обязательной сдаче работы, публикации и полям обучения: риск accessibility и изменения привычной семантики. Нужны обычная клавиатура, статическое reduced-motion состояние и текстовый результат. Это требования проекта, не подтверждённые свойства всех примеров React Bits.

## DesignBookmark — Motion

[Motion](https://designbookmark.com/motion) — витрина живых animated UI, с копированием кода/инструкций для Claude/Codex. Есть собственные доступные примеры (например, Loading to success, Step progress, Sidebar collapse), PRO-позиции и ссылки на сторонние Kokonut UI/SmoothUI. Это не единая React package с общим dependency contract.

Отдельный [Skills directory](https://designbookmark.com/skills) — подборка внешних agent skills с install-командами. Подборка не означает общую лицензию и не разрешает автоустановку. [Terms](https://designbookmark.com/terms), датированные26.11.2026, описывают главным образом directory/listing; открытая страница не установила однозначную code-license для всех собственных Motion snippets. Поэтому лицензия конкретных Motion assets — **UNVERIFIED**, несмотря на доступные Copy code и заголовок про бесплатные компоненты. PRO и third-party assets требуют самостоятельной проверки условий источника. Ничего не покупалось и не копировалось.

**Пригодность, наша оценка:** полезные референсы — status feedback, step progression, аккуратное раскрытие панели. Неподтверждённые dependencies/keyboard/reduced-motion/performance нельзя считать свойствами всего каталога. Избегать cursor-magnetic controls, compulsory hold-to-publish, liquid text на уроках, бесконечных AI-thinking эффектов и искусственного streaming. Нативная копия визуального принципа на существующем CSS/Motion предпочтительнее неясно лицензированного snippet.

## Сопоставление с существующим приложением

| Кандидат | Место AI Courses | Польза | Accessibility | Стоимость/сложность | Лицензия подхода |
|---|---|---|---|---|---|
| 1. saving→saved/failed | Studio editor state, Notice, submission status | Ясно, принят ли запрос; не объявлять новый ввод сохранённым | Текст/live-status сохраняется; без автоисчезающей ошибки | Низкая / низкая, opacity/transform120–180ms | Собственный CSS/SVG, уже установленный Motion |
| 2. Expand/collapse AI Guide и compact navigation | AIGuide, LessonCourseSidebar, Studio mobile menu | Понятная связь toggle и панели | aria-expanded, Escape/focus; reduced сразу; hidden/inert не откладывать | Низкая–средняя / средняя; не layout-анимация всего длинного ответа | Собственная реализация на текущих инструментах |
| 3. Подтверждённое обновление progress | Profile/lesson progress | Различимо сохранённое продвижение | Числа/подписи первичны; без ложных0% и animation на refresh | Низкая / средняя; одна короткая value transition | Текущие компоненты, без стороннего кода |
| 4. Studio notice appearance | Notice и contextual retry | Читаемый результат конкретного действия | Ошибка не исчезает по таймеру; focus не переносить без причины | Низкая / низкая; без blur/filter | Собственный CSS/Motion |

Это максимум4 кандидата, не backlog всех эффектов из референсов. Не задерживать действие ради анимации. Стоимость здесь прогноз, не browser benchmark.

Будущая RAG/source presentation: сейчас не реализуется. Не изображать retrieval stages, sources или проценты до появления реального backend-контракта; не показывать reasoning trace/секретный контекст. После отдельной F-задачи применить статусы1 и раскрытие2 с авторизованными источниками.

## Условия допуска любого заимствования

Проверить точный source/version/license/dependencies, RU/KK/EN и keyboard, prefers-reduced-motion, отсутствие remount/draft loss, disabled/pending/retry, отсутствие layout shift и animation вне viewport. Измерять в Firefox на реальном оборудовании; статическая лицензия или красивое demo не подтверждает accessibility/performance. Не включать защищённые данные в демонстрации. Текущий `motion/react` и CSS достаточны для предложенных четырёх улучшений.
