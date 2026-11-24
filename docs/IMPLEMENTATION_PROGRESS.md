# Ход реализации

Последнее обновление: 24.11.2026.

## Текущий этап

Этап 4 — визуальный аудит, документация и повторная проверка — завершён. Код
диагностики, улучшения 2D/3D-представления и исправление repair проверены в
рабочем и новом чистом окружениях. Осталась только ручная репетиция мышью по
`docs/DEFENSE_CHECKLIST.md`.

## Реализовано

- GUI-загрузка папки, обнаружение и выбор CT-серии без смешивания Series/Frame of Reference.
- Двухпроходное bounded-memory чтение, геометрическая сортировка IOP/IPP и физическая LPS-геометрия.
- Посрезовое преобразование stored values в подтверждённые HU с исключением Pixel Padding.
- Threshold и 6-связный Region Growing от выбранного кликом seed с регулируемым локальным перепадом HU.
- 3D binary mask и настоящий Marching Cubes с физическими координатами.
- Smoothing, topology-safe decimation и фактический repair с метриками до/после.
- Экспорт именно показанной active mesh в binary STL.
- Фоновые операции, защита от stale results, прогресс, отмена Region Growing и безопасное закрытие окна.
- Scrollable GUI, понятные метаданные/ошибки и VTK TrackballCamera.
- 2D-overlay маски, постоянные количественные метрики, HU-пресеты и предупреждение
  об анизотропии.
- Безопасный volume-режим с физическим `opacity_unit_distance`, отдельной
  display-only интерполяцией и экспериментальным shading, выключенным по
  умолчанию.
- Smooth-shaded surface, переключаемые рёбра, reset camera и сравнение
  исходной/обработанной сетки без расхождения с экспортом.
- Repair выбирает крупнейшую компоненту по физической площади, а не по числу
  треугольников; опасная операция явно подписана и выключена по умолчанию.

## Фактически проверено

- Чистая установка Python 3.12: `pip check` без конфликтов; импорт из другого каталога успешен.
- Рабочее окружение: `56 passed in 5.83s`; чистое окружение:
  `56 passed in 8.70s`; в обоих случаях `pip check` без конфликтов.
- Видимый запуск: `APP_VISIBLE True`, окно 1400×860.
- Qt mouse click выбирает правильную координату seed; folder-picker проходит полный background workflow.
- Две обезличенные серии TCIA RIDER Pilot из разных исследований: каждая
  33×512×512, фактический шаг срезов 10 мм, анизотропия 14–15×.
- Новая публичная TCIA LIDC-IDRI серия: 250×512×512, spacing
  1×0,833984×0,833984 мм; ZIP и 250 DICOM сверены по SHA-256.
- На тонкосрезовой серии повторены load, HU threshold, Marching Cubes, smoothing,
  decimation, binary STL export и независимый STL parse.
- Видимый Qt/VTK показал читаемую binary mask и освещённую surface; сохранены
  whole-window screenshots. Экспериментальный volume shading признан
  нестабильным на текущем драйвере и выключен по умолчанию.
- Контролируемый repair: boundary `60→0`, components `2→1`, сохранена крупная
  сфера. На реальной RIDER-серии physical-area keep-largest сохранил стол
  томографа, что документировано как ограничение глобального threshold.
- Новый STL: 1 692 072 треугольника, bounds совпали с ошибкой не более
  0,000013 мм; Paint 3D открыл файл и остался отзывчивым.
- Peak RSS полного thin-slice pipeline: 1641 МиБ.

## Git

- Корень и ветка проверены: `feat/lab5-implementation`.
- В индексе нет `.venv`, DICOM, STL, caches или локальных настроек.
- Локальные DICOM, ZIP, STL и screenshots находятся только в игнорируемых
  каталогах; в Git добавляются лишь код, тесты и документация.
- DICOM и рабочее окружение сохранены локально, `git push` не выполнялся.

## Известные ограничения вне рубрикатора

- Enhanced CT/multi-frame, gantry tilt/shear и irregular spacing не ресэмплируются, а отклоняются с объяснением.
- Реальные JPEG/JPEG-LS/JPEG 2000 серии не испытаны; uncompressed и RLE покрыты.
- Стресс-тест около лимита 300 млн voxels не выполнялся.
- Системный Windows automation helper недоступен, поэтому человеку нужно повторить rotate/zoom/pan и визуальный просмотр STL перед защитой.
- Полный isotropic resampling не добавлен: при 10-мм шагах он создавал бы
  интерполированные слои, увеличивал память примерно в 14–15 раз и не
  восстанавливал бы отсутствующую анатомию.

## Команды

```powershell
.\.venv\Scripts\python.exe -m pip check
$env:QT_API = "pyside6"
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest -q
Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m ct_reconstruction
```
