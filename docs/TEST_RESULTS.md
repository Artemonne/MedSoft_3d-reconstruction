# Фактические результаты тестирования

Дата последнего прогона после визуального аудита: 24.11.2026

ОС: Windows 11 x64

Python: CPython 3.12 x64

Ветка: `feat/lab5-implementation`

Этот файл фиксирует только выполненные проверки. DICOM-наборы, STL и скриншоты находятся в игнорируемых каталогах и не входят в Git.

## Результат после аудита визуализации

```text
$env:QT_API='pyside6'
$env:QT_QPA_PLATFORM='offscreen'
.\.venv\Scripts\python.exe -m pytest -q
........................................................                 [100%]
56 passed in 5.83s

.\.venv\Scripts\python.exe -m pip check
No broken requirements found.
```

Добавлены проверки диагностического overlay, статистики маски, предупреждения
об анизотропии, асимметричного C-order `[z,y,x] → VTK`, HU-пресетов,
сравнения исходной/обработанной поверхности и физического выбора крупнейшей
компоненты repair. Последняя регрессия выявила, что прежняя реализация могла
оставить маленький плотно тесселированный фрагмент вместо крупной поверхности;
ошибка исправлена.

## Чистая установка и автоматические тесты

После всех изменений создано новое отдельное окружение
`tmp/visual-audit-clean-venv`:

```text
python -m venv tmp/visual-audit-clean-venv
tmp\visual-audit-clean-venv\Scripts\python.exe -m pip install -e ".[test]"
tmp\visual-audit-clean-venv\Scripts\python.exe -m pip check
No broken requirements found.

$env:QT_API='pyside6'
$env:QT_QPA_PLATFORM='offscreen'
tmp\visual-audit-clean-venv\Scripts\python.exe -m pytest -q
........................................................                 [100%]
56 passed in 8.70s
```

До визуального аудита отдельно проверялись импорт и запуск из `%TEMP%`, без
опоры на текущий каталог: установленный пакет импортировался, окно `MainWindow`
создавалось размером 1400x860. Видимый запуск также подтвердил
`APP_VISIBLE True`, размер 1400x860 и штатное закрытие. Актуальный чистый прогон
всех 56 тестов приведён выше.

Тесты покрывают: разбиение серий по UID/Frame of Reference, сортировку по IOP/IPP, HU rescale и padding, отказ для неподтверждённых HU и непригодной геометрии, oblique LPS-преобразование, threshold, 6-связный Region Growing, Marching Cubes, топологические метрики, repair, независимый разбор binary STL, гонки фоновых задач, folder-picker workflow, координатный Qt mouse click и включённый `vtkInteractorStyleTrackballCamera`.

## Реальные обезличенные CT

Источник: публичная коллекция TCIA RIDER Pilot (CC BY 4.0, DOI `10.7937/m87f-mz83`). Через NBIA API локально загружены две classic single-frame CT-серии из разных исследований одного и того же публичного набора:

| SeriesInstanceUID | Размер | Spacing `[z,y,x]`, мм | HU | Независимая сверка |
|---|---:|---:|---:|---|
| `1.3.6.1.4.1.9328.50.2.132604` | 33×512×512 | 10.0×0.703125×0.703125 | −2048…3071 | VTK: dimensions/spacing/range совпали |
| `1.3.6.1.4.1.9328.50.2.50427` | 33×512×512 | 10.0×0.664062×0.664062 | −2048…3071 | VTK: dimensions/spacing/range совпали |

Это два разных `StudyInstanceUID`. Файлы DICOM размещались под `test-data/tcia/`; каталог исключён `.gitignore`.

Порог `400 HU`:

| Серия | Вокселей маски | Вершин MC | Треугольников MC | Boundary | Non-manifold | Компонент |
|---|---:|---:|---:|---:|---:|---:|
| `…132604` | 105 377 | 294 116 | 580 220 | 0 | 57 | 4 682 |
| `…50427` | 133 270 | 431 954 | 857 236 | 0 | 162 | 7 873 |

Повторный pipeline на обеих сериях включал load → threshold → Region Growing →
MC → metrics → smooth → topology-safe decimate → binary STL → независимый
parser. Серия `…50427`: mask 133 270, MC 857 236 треугольников, после обработки
769 346. Серия `…132604`: mask 105 377, Region Growing 566 voxels. Исторический
keep-largest до визуального аудита давал 104 466 треугольников и 9 non-manifold
рёбер, но не доказывал сохранение правильной компоненты.

После исправления выбор выполняется по физической площади. На `…132604`
получено `components 4682→1`, `non-manifold 57→0`, 77 202 треугольника;
визуально сохранён стол томографа. Это подтверждает работу операции, но не
является рекомендуемой анатомической сегментацией. Repair на контролируемом
фантоме дал boundary `60→0`, components `2→1` и сохранил крупную сферу.
Triangle count и bounds STL по-прежнему независимо совпадают с активной сеткой.

### Тонкосрезовая серия для сравнения

Для отделения ошибок приложения от ограничений данных дополнительно загружена
публичная TCIA LIDC-IDRI серия
`1.3.6.1.4.1.14519.5.2.1.6279.6001.404768898286087278137462774930`:

| Параметр | Результат |
|---|---:|
| Размер | 250×512×512 |
| Spacing `[z,y,x]` | 1,0×0,833984×0,833984 мм |
| HU range | −1000…3000 |
| Маска 400 HU | 534 164 voxels (0,815%) |
| Median IoU соседних масок | 0,634 |
| Marching Cubes | 1 877 964 треугольника |
| После topology-safe decimation | 1 692 072 треугольника (−9,9%) |

Независимый `vtkDICOMImageReader` совпал по dimensions, spacing и HU range.
ZIP и распакованные 250 DICOM + LICENSE сверены по SHA-256. Полный pipeline
занял: load 2,43 с; threshold 0,062 с; Marching Cubes 2,53 с; smoothing
11,70 с; decimation 17,46 с; STL export 4,79 с. Peak RSS составил 1641 МиБ.
Независимый binary STL parser подтвердил 1 692 072 треугольника, точный размер
84 603 684 байта и bounds с максимальным отклонением 0,000013 мм.

Это проверка на объёмах до 65,5 млн вокселей, но не стресс-тест предельной
серии в сотни миллионов вокселей.

## Видимый GUI на Windows

Исторический видимый end-to-end прогон на RIDER `…132604` до исправления выбора
компоненты дал:

```text
threshold 400 HU: 105377 voxels
threshold 1000 HU: 12169 voxels
Region Growing, seed (10,307,243), tolerance 50 HU: 566 voxels
decimate target 50%: actual removal 16.4%
repair keep-largest (старая реализация): components 4682 -> 1; non-manifold 57 -> 9
export: real_gui_audit.stl, 5 223 384 bytes
```

После аудита обычное видимое Qt/VTK-окно повторно запущено на тонкосрезовой
серии. Сохранены whole-window screenshots бинарной маски и освещённой surface,
вариант с рёбрами треугольников и 2D-overlay. Безопасный режим volume
(`shade=False`, linear display interpolation) и smooth-shaded surface читаемы.
Экспериментальный volume shading на фактическом Windows OpenGL-драйвере сделал
маску почти чёрной, поэтому он выключен по умолчанию и не засчитан как удачный
режим. Визуально просмотрены axial CT, overlay, метрики, mask, mesh и переключение
рёбер.

Системный драйвер Windows automation остался недоступен (`native pipe`, `os error 2`). Поэтому физический rotate/zoom/pan человеком остаётся ручной репетицией. При этом координатный Qt mouse click действительно проходит через `SliceView.mousePressEvent`, folder-picker запускает фоновую загрузку, а VTK interactor включён в режиме TrackballCamera.

## STL во внешнем приложении

Blender, MeshLab, 3D Slicer, Assimp и F3D в системе не найдены. Старый финальный
`rider_0073_study_132603_final.stl` открывался Paint 3D; окно имело правильное
имя файла и состояние `Responding=True`. Новый тонкосрезовый STL также открыт
Paint 3D, процесс `PaintStudio.View` остался `Responding=True`, но визуально
проверить окно через недоступный Windows automation helper не удалось.

Независимая проверка без PyVista/VTK подтвердила binary STL header/count/size, конечность координат, triangle count и bounds; VTK round-trip также совпал. Требование экспорта исходного задания закрыто; визуальную репетицию в Paint 3D следует повторить перед защитой.

## Что не проверено

- Enhanced CT/multi-frame и реальные JPEG/JPEG-LS/JPEG 2000 серии; они не заявлены основным профилем, Enhanced CT отклоняется.
- Реальная серия с gantry tilt, irregular spacing или несовместимыми orientation; такие данные намеренно отклоняются до реконструкции.
- Пиковая память на объёме, близком к программному лимиту 300 млн вокселей.
- Физический rotate/zoom/pan человеком, визуальная оценка нового STL человеком
  и сравнение в 3D Slicer; точные шаги приведены в `docs/DEFENSE_CHECKLIST.md`.
