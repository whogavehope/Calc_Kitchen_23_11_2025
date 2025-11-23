# main.py
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import pandas as pd
import uvicorn
from typing import Optional
import json

app = FastAPI(title="Калькулятор модулей")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

def safe_str(x) -> str:
    if pd.isna(x) or x is None:
        return ""
    s = str(x).strip()
    return s if s.lower() not in ("nan", "", "none") else ""

# -----------------
# Загрузка данных из Excel
# -----------------
try:
    df = pd.read_excel("data.xlsx", sheet_name="modules")
    kf_korp = pd.read_excel("data.xlsx", sheet_name="kf_korp")
    furn = pd.read_excel("data.xlsx", sheet_name="furn")
    kompl = pd.read_excel("data.xlsx", sheet_name="kompl")
    polki = pd.read_excel("data.xlsx", sheet_name="polki")
    color_korp = pd.read_excel("data.xlsx", sheet_name="color_korp")
    color_fasades = pd.read_excel("data.xlsx", sheet_name="color_fasades")
    frez = pd.read_excel("data.xlsx", sheet_name="frez")
    price_collections = pd.read_excel("data.xlsx", sheet_name="price_collections")
    grass = pd.read_excel("data.xlsx", sheet_name="grass")

    # Применяем safe_str ко всем строковым столбцам
    for sheet_df in [df, kf_korp, furn, kompl, polki, color_korp, color_fasades, frez, price_collections, grass]:
        for col in sheet_df.select_dtypes(include=['object']).columns:
            sheet_df[col] = sheet_df[col].apply(safe_str)

    polki_types = sorted(set(polki["Изделие"].dropna().apply(safe_str).tolist())) if not polki.empty else []
    color_options = sorted(set(color_korp["Цвета"].dropna().apply(safe_str).tolist())) if not color_korp.empty else []
    collection_options = sorted(set(price_collections["Коллекция"].dropna().apply(safe_str).tolist())) if not price_collections.empty else []
    categories = sorted(set(df.iloc[:, 1].dropna().apply(safe_str).tolist())) if not df.empty and df.shape[1] > 1 else []

    print("=== УСПЕШНАЯ ЗАГРУЗКА ДАННЫХ ===")
    print("Категории:", categories)
    print("Коллекции:", collection_options)
    print("Цвета корпуса:", color_options)
    print("Типы полок:", polki_types)
    print("Кол-во строк в modules:", len(df))
    print("Кол-во строк в color_fasades:", len(color_fasades))
    print("Кол-во строк в frez:", len(frez))

except Exception as e:
    print(f"❌ ОШИБКА ЗАГРУЗКИ ДАННЫХ: {e}")
    df = pd.DataFrame()
    kf_korp = pd.DataFrame()
    furn = pd.DataFrame()
    kompl = pd.DataFrame()
    polki = pd.DataFrame()
    color_korp = pd.DataFrame()
    color_fasades = pd.DataFrame()
    frez = pd.DataFrame()
    price_collections = pd.DataFrame()
    grass = pd.DataFrame()
    polki_types = []
    color_options = []
    collection_options = []
    categories = []

cart = []
facade_cart = []

def calculate_facade_area(selected_module: str, height: float, width: float, depth: float, nisha_height: float = 0.0) -> float:
    if not selected_module:
        return 0.0

    row = df[df.iloc[:, 0] == selected_module]
    if row.empty:
        return 0.0

    formula_col_name = "Формула_расчета_фасадов"
    if formula_col_name not in df.columns:
        return 0.0

    formula_raw = row.iloc[0][formula_col_name]
    if not formula_raw:
        return 0.0

    formula = str(formula_raw).strip()
    
    eval_vars = {
        "height": height,
        "width": width,
        "depth": depth,
        "nisha": nisha_height
    }

    try:
        area = eval(formula, {"__builtins__": {}}, eval_vars)
        return float(area)
    except Exception:
        return 0.0

def calculate_facade_price(collection: str, frez_type: str, color: str, thickness: str, 
                          facade_type: str, grass_color: str, facade_area: float) -> float:
    if not all([collection, frez_type, color, thickness, facade_type]) or facade_area <= 0:
        return 0.0

    price_group = None
    discount = 0.0
    
    if collection == "Softline Marine":
        price_group = frez_type.strip()
        film_category = ""
    else:
        color_row = color_fasades[
            (color_fasades["Коллекция"] == collection) &
            (color_fasades["Номер цвета"] == color)
        ]
        if color_row.empty:
            return 0.0

        price_group_raw = color_row.iloc[0].get("Ценовая группа")
        film_category_raw = color_row.iloc[0].get("Категория пленки")
        discount_raw = color_row.iloc[0].get("Скидка")

        if not price_group_raw:
            return 0.0
            
        price_group = price_group_raw
        film_category = film_category_raw if film_category_raw else ""

        if discount_raw:
            try:
                discount = float(discount_raw)
                discount = max(0.0, min(1.0, discount))
            except (ValueError, TypeError):
                discount = 0.0

    filtered_pc = price_collections[
        (price_collections["Коллекция"] == collection) &
        (price_collections["Ценовая группа"] == price_group)
    ]
    
    if collection != "Softline Marine" and film_category:
        filtered_pc = filtered_pc[
            filtered_pc["Категория пленки"] == film_category
        ]

    if filtered_pc.empty:
        return 0.0

    row = filtered_pc.iloc[0]

    try:
        thickness_val = int(float(thickness))
    except (ValueError, TypeError):
        thickness_val = 19
        
    col = None
    if facade_type == "Глухая":
        if thickness_val == 16:
            col = "Цена глухих 16 мм"
        elif thickness_val in (18, 19):
            col = "Цена глухих 18_19 мм"
        elif thickness_val in (20, 22):
            col = "Цена глухих 22 мм"
        else:
            col = "Цена глухих 18_19 мм"
    elif facade_type == "Витрина":
        if thickness_val == 16:
            col = "Цена витрин 16 мм"
        elif thickness_val in (18, 19):
            col = "Цена витрин 18_19 мм"
        elif thickness_val in (20, 22):
            col = "Цена витрин 22 мм"
        else:
            col = "Цена витрин 18_19 мм"
    elif facade_type == "Решетка":
        if thickness_val == 16:
            col = "Цена глухих 16 мм"
        elif thickness_val in (18, 19):
            col = "Цена глухих 18_19 мм"
        elif thickness_val in (20, 22):
            col = "Цена глухих 22 мм"
        else:
            col = "Цена глухих 18_19 мм"

    if col not in row or not row[col]:
        return 0.0
        
    base_price_per_m2 = float(row[col])
    discounted_price_per_m2 = base_price_per_m2 * (1 - discount)

    frez_row = frez[
        (frez["Коллекция"] == collection) &
        (frez["Фрезеровка"] == frez_type)
    ]
    
    frez_surcharge = 0.0
    is_complex_frez = False

    if facade_type == "Решетка":
        is_complex_frez = True
    elif not frez_row.empty:
        frez_type_val = frez_row.iloc[0].get("Тип Фрезеровки")
        if frez_type_val and str(frez_type_val).strip().lower() == "сложная":
            is_complex_frez = True
            
        surcharge_val = frez_row.iloc[0].get("Доплата_руб_м2")
        if surcharge_val:
            try:
                frez_surcharge = float(surcharge_val)
            except (ValueError, TypeError):
                frez_surcharge = 0.0

    complex_frez_surcharge_per_m2 = 0.0
    if is_complex_frez:
        complex_frez_surcharge_per_m2 = discounted_price_per_m2 * 0.25

    total_price_per_m2 = discounted_price_per_m2 + frez_surcharge + complex_frez_surcharge_per_m2
    total_price_before_grass = total_price_per_m2 * facade_area

    grass_price = 0.0
    if facade_type in ["Витрина", "Решетка"] and grass_color:
        grass_row = grass[grass["Цвет стекла"] == grass_color]
        if not grass_row.empty:
            grass_price_per_m2_raw = grass_row.iloc[0]["Цена"]
            if grass_price_per_m2_raw:
                try:
                    grass_price_per_m2 = float(grass_price_per_m2_raw)
                    grass_price = grass_price_per_m2 * facade_area
                except ValueError:
                    grass_price = 0.0

    total_price = total_price_before_grass + grass_price
    return total_price

def calculate_module_price(selected_module: str, selected_color: str, selected_kompl: str,
                          height: float, width: float, depth: float, nisha_height: float,
                          polki_count: int, polki_type: str) -> dict:
    if not selected_module:
        return {
            "price_corp": 0.0,
            "price_furn": 0.0,
            "price_kompl": 0.0,
            "price_polki": 0.0,
            "total_price": 0.0
        }

    price_row = df[df.iloc[:, 0] == selected_module]
    if price_row.empty:
        return {
            "price_corp": 0.0,
            "price_furn": 0.0,
            "price_kompl": 0.0,
            "price_polki": 0.0,
            "total_price": 0.0
        }

    color_row = color_korp[color_korp["Цвета"] == selected_color]
    color_category = "Базовый"
    if not color_row.empty:
        cat = color_row.iloc[0]["Категория"]
        color_category = cat if cat else "Базовый"

    base_price_col = 12 if color_category == "Базовый" else 13
    base_price = price_row.iloc[0, base_price_col]
    if not base_price:
        base_price = 0.0

    baz_height = price_row.iloc[0, 14]
    baz_width = price_row.iloc[0, 15]
    baz_depth = price_row.iloc[0, 16]
    if not baz_height: baz_height = 0.0
    if not baz_width: baz_width = 0.0
    if not baz_depth: baz_depth = 0.0

    coeff_height = price_row.iloc[0, 17]
    coeff_width = price_row.iloc[0, 18]
    coeff_depth = price_row.iloc[0, 19]
    if not coeff_height: coeff_height = 0.0
    if not coeff_width: coeff_width = 0.0
    if not coeff_depth: coeff_depth = 0.0

    price_corp = float(base_price)
    price_corp += ((price_corp * coeff_width - price_corp) / 100) * round(width - baz_width, 0)
    price_corp += ((price_corp * coeff_height - price_corp) / 100) * round(height - baz_height, 0)
    if (depth - baz_depth) > 0 and coeff_depth != 0:
        price_corp += ((price_corp * coeff_depth - price_corp) / 100) * round(depth - baz_depth, 0)

    price_furn = 0.0
    if not kf_korp.empty:
        kf_rows = kf_korp[kf_korp['name_module'] == selected_module]
        for _, row in kf_rows.iterrows():
            try:
                name_furn = row['name_furn']
                quantity = row['quanity']
                condition = row.get('condition', '')
                if isinstance(condition, str) and condition.strip():
                    if eval(condition, {}, {
                        "actual_width": width,
                        "actual_height": height,
                        "actual_depth": depth
                    }):
                        if row.get('name_furn_changed'):
                            name_furn = row['name_furn_changed']
                        if row.get('changed_quantity'):
                            quantity = row['changed_quantity']
                furn_row = furn[furn['name_furn'] == name_furn]
                if not furn_row.empty:
                    furn_price = furn_row.iloc[0]['price']
                    if not furn_price:
                        furn_price = 0.0
                    price_furn += float(furn_price) * float(quantity)
            except Exception:
                continue

    price_kompl = 0.0
    if not kompl.empty and selected_kompl:
        kompl_rows = kompl[
            (kompl["name_module"] == selected_module) &
            (kompl["number_kompl"] == selected_kompl)
        ]

        for _, row in kompl_rows.iterrows():
            try:
                name_furn = row['name_furn']
                quantity = row['quanity']
                condition = row.get('condition', '')

                if isinstance(condition, str) and condition.strip():
                    eval_vars = {
                        "actual_width": width,
                        "actual_height": height,
                        "actual_depth": depth,
                        "nisha_height": nisha_height
                    }

                    if "case_1:" in condition or "case_2:" in condition:
                        parts = condition.split("case_2:")
                        case_1_expr = parts[0].replace("case_1:", "").strip()
                        case_2_expr = parts[1].strip() if len(parts) > 1 else ""

                        case_1 = eval(case_1_expr, {}, eval_vars) if case_1_expr else False
                        case_2 = eval(case_2_expr, {}, eval_vars) if case_2_expr else False

                        if case_1 and row.get('changed_quantity'):
                            quantity = row['changed_quantity']
                        elif case_2 and row.get('changed_quantity_case_2'):
                            quantity = row['changed_quantity_case_2']

                    else:
                        if eval(condition, {}, eval_vars):
                            if row.get('name_furn_changed'):
                                name_furn = row['name_furn_changed']
                            if row.get('changed_quantity'):
                                quantity = row['changed_quantity']

                furn_row = furn[furn['name_furn'] == name_furn]
                if not furn_row.empty:
                    furn_price = furn_row.iloc[0]['price']
                    if not furn_price:
                        furn_price = 0.0
                    price_kompl += float(furn_price) * float(quantity)

            except Exception as e:
                print(f"Ошибка при обработке комплектации: {e}")
                continue

    price_polki = 0.0
    try:
        if polki_count > 0 and polki_type:
            if polki_type == "ЛДСП":
                col_name = 'Формула_расчета_полок'
            else:
                col_name = 'Формула_расчета_стеклянных_полок'

            formula = str(price_row.iloc[0][col_name]).strip()
            if not formula or formula.lower() in ["нет", "", "nan"]:
                formula = "0"

            eval_vars = {
                "width": width,
                "depth": depth,
                "height": height
            }

            try:
                area = eval(formula, {}, eval_vars)
            except Exception:
                area = 0

            row_polka = polki[polki["Изделие"] == polki_type]
            if not row_polka.empty:
                try:
                    price_m2 = float(row_polka.iloc[0]["Цена,м2"])
                    price_polki = float(area) * price_m2 * polki_count
                except Exception:
                    price_polki = 0
    except Exception:
        price_polki = 0

    total_price = price_corp + price_furn + price_kompl + price_polki

    return {
        "price_corp": round(price_corp, 2),
        "price_furn": round(price_furn, 2),
        "price_kompl": round(price_kompl, 2),
        "price_polki": round(price_polki, 2),
        "total_price": round(total_price, 2)
    }

def calculate_facade_size(formula: str, height: float, width: float, depth: float) -> tuple:
    if not formula:
        return 0.0, 0.0

    formula = str(formula).strip()
    import re

    height_match = re.search(r"height_fas\s*=\s*\(?([^)]+)\)?", formula)
    width_match = re.search(r"width_fas\s*=\s*\(?([^)]+)\)?", formula)

    height_fas = 0.0
    width_fas = 0.0

    if height_match:
        height_expr = height_match.group(1).strip()
        try:
            height_fas = eval(height_expr, {"__builtins__": {}}, {"height": height, "width": width, "depth": depth})
        except:
            height_fas = 0.0

    if width_match:
        width_expr = width_match.group(1).strip()
        try:
            width_fas = eval(width_expr, {"__builtins__": {}}, {"height": height, "width": width, "depth": depth})
        except:
            width_fas = 0.0

    return float(height_fas), float(width_fas)

def calculate_facade_price_by_size(collection: str, frez_type: str, color: str, thickness: str,
                                  facade_type: str, grass_color: str, height: float, width: float, depth: float, nisha_height: float) -> float:
    facade_area = height * width
    return calculate_facade_price(collection, frez_type, color, thickness, facade_type, grass_color, facade_area)

@app.get("/", response_class=HTMLResponse)
async def main_page(request: Request):
    default_category = categories[0] if categories else ""
    return templates.TemplateResponse("index.html", {
        "request": request,
        "categories": categories,
        "color_options": color_options,
        "collection_options": collection_options,
        "polki_types": polki_types,
        "default_category": default_category
    })

@app.get("/api/types")
async def get_types(category: str):
    if df.empty:
        return {"types": []}
    filtered_df = df[df.iloc[:, 1] == category]
    types = sorted(set(filtered_df.iloc[:, 3].dropna().apply(safe_str).tolist()))
    return {"types": types}

@app.get("/api/fillings")
async def get_fillings(category: str, type_val: str):
    if df.empty:
        return {"fillings": []}
    filtered_df = df[(df.iloc[:, 1] == category) & (df.iloc[:, 3] == type_val)]
    fillings = sorted(set(filtered_df.iloc[:, 5].dropna().apply(safe_str).tolist()))
    return {"fillings": fillings}

@app.get("/api/modules")
async def get_modules(category: str, type_val: str, filling: str):
    if df.empty:
        return {"modules": []}
    filtered_df = df[(df.iloc[:, 1] == category) & (df.iloc[:, 3] == type_val) & (df.iloc[:, 5] == filling)]
    modules = sorted(set(filtered_df.iloc[:, 0].dropna().apply(safe_str).tolist()))
    return {"modules": modules}

@app.get("/api/module_defaults")
async def get_module_defaults(module: str):
    if df.empty or not module:
        return {"error": "Модуль не найден"}

    row = df[df.iloc[:, 0] == module]
    if row.empty:
        return {"error": "Модуль не найден"}

    module_data = row.iloc[0]
    defaults = {}

    defaults["height"] = float(module_data[14]) if module_data[14] else 2000.0
    defaults["width"] = float(module_data[15]) if module_data[15] else 600.0
    defaults["depth"] = float(module_data[16]) if module_data[16] else 600.0

    width_options_str = safe_str(module_data[28])
    if width_options_str:
        try:
            width_options = sorted(set(int(x.strip()) for x in width_options_str.split(",") if x.strip().isdigit()))
            defaults["width_options"] = width_options
        except Exception:
            defaults["width_options"] = None
    else:
        defaults["width_options"] = None

    nisha_required = safe_str(module_data[20]).lower() == "да"
    defaults["nisha_required"] = nisha_required

    if nisha_required:
        size_options_str = safe_str(module_data[27])
        if size_options_str:
            try:
                nisha_options = sorted(set(int(x.strip()) for x in size_options_str.split(",") if x.strip().isdigit()))
                defaults["nisha_options"] = nisha_options
                defaults["nisha_default"] = nisha_options[0] if nisha_options else ""
            except Exception:
                defaults["nisha_options"] = None
                defaults["nisha_default"] = ""
        else:
            defaults["nisha_options"] = None
            defaults["nisha_default"] = ""

    min_polki = int(module_data[22]) if module_data[22] else 0
    max_polki = int(module_data[23]) if module_data[23] else 0
    default_polki = int(module_data[24]) if module_data[24] else max_polki
    if default_polki < min_polki:
        default_polki = min_polki
    elif default_polki > max_polki:
        default_polki = max_polki

    defaults["polki_min"] = min_polki
    defaults["polki_max"] = max_polki
    defaults["polki_default"] = default_polki

    glass_access = safe_str(module_data[25]).lower() == "да"
    available_polki_types = polki_types.copy()
    if not glass_access:
        available_polki_types = [t for t in available_polki_types if t != "Стекло"]
    defaults["available_polki_types"] = available_polki_types

    defaults["facade_count"] = int(module_data.get("Количество_фасадов", 0)) if module_data.get("Количество_фасадов") else 0

    for i in range(1, 5):
        col_name = f"Размеры {i} фасада"
        raw_val = safe_str(module_data.get(col_name, ""))
        defaults[col_name] = raw_val

    return defaults

@app.get("/api/kompl")
async def get_kompl(module: str):
    if kompl.empty or not module:
        return {"kompl_options": ["Комплектация №2"]}
    
    rows = kompl[kompl["name_module"] == module]
    if rows.empty:
        return {"kompl_options": ["Комплектация №2"]}
    kompl_options = sorted(set(rows["number_kompl"].dropna().apply(safe_str).tolist()))
    return {"kompl_options": kompl_options or ["Комплектация №2"]}

@app.get("/api/frez")
async def get_frez(collection: str):
    if frez.empty or not collection:
        return {"frez_options": ["Без фрезеровки"]}
    
    filtered_frez = frez[frez["Коллекция"] == collection]
    frez_options = sorted(set(filtered_frez["Фрезеровка"].dropna().apply(safe_str).tolist())) if not filtered_frez.empty else ["Без фрезеровки"]
    return {"frez_options": frez_options}

@app.get("/api/facade_colors")
async def get_facade_colors(collection: str):
    if color_fasades.empty or not collection:
        return {"color_options": ["Без цвета"]}
    
    filtered_colors = color_fasades[color_fasades["Коллекция"] == collection]
    if filtered_colors.empty:
        return {"color_options": ["Без цвета"]}
    color_options = sorted(set(filtered_colors["Номер цвета"].dropna().apply(safe_str).tolist()))
    return {"color_options": color_options or ["Без цвета"]}

@app.get("/api/thickness")
async def get_thickness(collection: str, frez_type: str):
    if frez.empty or not collection or not frez_type:
        return {"thickness_options": ["19"]}
    
    filtered = frez[
        (frez["Коллекция"] == collection) &
        (frez["Фрезеровка"] == frez_type)
    ]
    
    thicknesses = set()
    for _, row in filtered.iterrows():
        for key in ["Толщина 1", "Толщина 2"]:
            val = row.get(key)
            if val and str(val).strip().isdigit():
                thicknesses.add(str(int(float(val))))
    thickness_options = sorted(thicknesses, key=int) if thicknesses else ["19"]
    return {"thickness_options": thickness_options}

@app.get("/api/facade_types")
async def get_facade_types(collection: str, frez_type: str):
    options = []
    if collection.lower() != "frame":
        options.append("Глухая")
    
    if not frez.empty and collection and frez_type:
        filtered = frez[
            (frez["Коллекция"] == collection) &
            (frez["Фрезеровка"] == frez_type)
        ]
        if not filtered.empty:
            has_vitrina = any(frez_row.get("Наличие_витрин", "").lower() == "да" for _, frez_row in filtered.iterrows())
            has_reshetka = any(frez_row.get("Наличие_решеток", "").lower() == "да" for _, frez_row in filtered.iterrows())
            if has_vitrina:
                options.append("Витрина")
            if has_reshetka:
                options.append("Решетка")
    
    return {"facade_types": options}

@app.get("/api/grass_colors")
async def get_grass_colors(facade_type: str):
    if facade_type in ["Витрина", "Решетка"]:
        grass_color_options = sorted(set(grass["Цвет стекла"].dropna().apply(safe_str).tolist())) if not grass.empty else []
        return {"grass_colors": grass_color_options}
    else:
        return {"grass_colors": []}

@app.post("/api/calculate_price")
async def calculate_total_price(
    module: str = Form(...),
    color: str = Form(...),
    kompl: str = Form(...),
    height: float = Form(...),
    width: float = Form(...),
    depth: float = Form(...),
    nisha_height: float = Form(0.0),
    polki_count: int = Form(0),
    polki_type: str = Form(""),
    collection: str = Form(""),
    frez_type: str = Form(""),
    facade_color: str = Form(""),
    facade_thickness: str = Form(""),
    facade_type: str = Form(""),
    grass_color: str = Form("")
):
    try:
        module_prices = calculate_module_price(
            module, color, kompl, height, width, depth, 
            nisha_height, polki_count, polki_type
        )
        
        facade_area = calculate_facade_area(module, height, width, depth, nisha_height)
        facade_price = calculate_facade_price(
            collection, frez_type, facade_color, facade_thickness,
            facade_type, grass_color, facade_area
        )
        
        total_price = module_prices["total_price"] + facade_price
        
        return {
            "module_prices": module_prices,
            "facade_area": round(facade_area, 2),
            "facade_price": round(facade_price, 2),
            "total_price": round(total_price, 2)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка расчета: {str(e)}")

@app.post("/api/add_to_cart")
async def add_to_cart(
    request: Request,
    module: str = Form(...),
    category: str = Form(...),
    type_val: str = Form(...),
    filling: str = Form(...),
    kompl_val: str = Form(...),
    height: float = Form(...),
    width: float = Form(...),
    depth: float = Form(...),
    qty: int = Form(...),
    total_price: float = Form(...)
):
    global cart
    cart.append({
        "module": module,
        "category": category,
        "type": type_val,
        "filling": filling,
        "kompl": kompl_val,
        "height": height,
        "width": width,
        "depth": depth,
        "qty": qty,
        "total_price": total_price
    })
    return {"success": True, "cart_size": len(cart)}

@app.get("/api/cart")
async def get_cart():
    return {"cart": cart}

@app.post("/api/remove_from_cart")
async def remove_from_cart(index: int = Form(...)):
    global cart
    if 0 <= index < len(cart):
        cart.pop(index)
        return {"success": True, "cart_size": len(cart)}
    else:
        raise HTTPException(status_code=400, detail="Неверный индекс")

@app.post("/api/add_to_facade_cart")
async def add_to_facade_cart(
    module: str = Form(...),
    collection: str = Form(...),
    frez_type: str = Form(...),
    facade_color: str = Form(...),
    facade_thickness: str = Form(...),
    facade_type: str = Form(...),
    grass_color: str = Form(...),
    facade_height: float = Form(...),
    facade_width: float = Form(...),
    facade_area: float = Form(...),
    qty: int = Form(...),
    total_price: float = Form(...)
):
    global facade_cart
    facade_cart.append({
        "module": module,
        "collection": collection,
        "frez_type": frez_type,
        "facade_color": facade_color,
        "facade_thickness": facade_thickness,
        "facade_type": facade_type,
        "grass_color": grass_color,
        "facade_height": facade_height,
        "facade_width": facade_width,
        "facade_area": facade_area,
        "qty": qty,
        "total_price": total_price
    })
    return {"success": True, "facade_cart_size": len(facade_cart)}

@app.get("/api/facade_cart")
async def get_facade_cart():
    return {"facade_cart": facade_cart}

@app.post("/api/remove_from_facade_cart")
async def remove_from_facade_cart(index: int = Form(...)):
    global facade_cart
    if 0 <= index < len(facade_cart):
        facade_cart.pop(index)
        return {"success": True, "facade_cart_size": len(facade_cart)}
    else:
        raise HTTPException(status_code=400, detail="Неверный индекс")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)