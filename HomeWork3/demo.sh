#!/usr/bin/env bash
# Демонстрация HW3. Запуск из папки проекта: bash demo.sh
# Другой интерпретатор: PYTHON=.venv/bin/python bash demo.sh
PY=${PYTHON:-python3}
step() { printf '\n==== %s ====\n' "$1"; }
run()  { printf '$ %s\n' "$*"; "$@"; echo "[код возврата: $?]"; }

step "1. Аннотированный AST: у каждого выражения виден тип (: int)"
run $PY main.py check examples/course/step03/good_multi_return.funny

step "2. Тот же AST в JSON: поле ty у узлов и symbols у функции (запись в build/typed.json)"
run $PY main.py check examples/course/step01/good_basic.funny --json --out build/typed.json
head -n 30 build/typed.json

step "3. Таблицы символов и вывод типов локальных (t, w, i без аннотации)"
run $PY main.py check examples/inference.fn --symbols

step "4. Обессахаривание b[0] = 42 с сохранением типов"
run $PY main.py check examples/course/step07/good_array_update_sugar.funny --desugar

step "5. Неизвестный идентификатор (диагностика ещё и в файл build/errors.txt)"
run $PY main.py check examples/course/step01/bad_unknown_identifier.funny --errors build/errors.txt
echo "--- build/errors.txt:"; cat build/errors.txt

step "6. Запись в параметр"
run $PY main.py check examples/course/step05/bad_modify_param.funny

step "7. Вызовы: тип и число аргументов, неизвестная функция, многозначный возврат"
run $PY main.py check examples/errors/types_calls.fn

step "8. Несколько ошибок за один запуск, включая конфликт выведенного типа"
run $PY main.py check examples/errors/types_multi.fn

step "9. Условие не логическое: if (r), assert r;"
run $PY main.py check examples/course/step04/bad_int_condition.funny
run $PY main.py check examples/course/step11/bad_assert_nonpredicate.funny

step "10. Синтаксическая ошибка: семантика не проверяется"
run $PY main.py check examples/course/step01/bad_missing_semicolon.funny

step "11. Расхождение в материалах курса: good_while_nested пишет в параметр n"
run $PY main.py check examples/course/step05/good_while_nested.funny

step "12. Тесты"
$PY main.py test | tail -n 3
$PY -m unittest discover -s tests -t . 2>&1 | tail -n 4
