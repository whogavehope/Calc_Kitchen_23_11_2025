// static/js/app.js
let currentCart = [];
let currentModuleDefaults = null;

function updateModuleImage() {
    const module = document.getElementById('module')?.value || '';
    const imgElement = document.getElementById('module-image');
    if (!imgElement) return;

    if (module) {
        const imagePath = `/static/images/${encodeURIComponent(module)}.jpg`;
        imgElement.src = imagePath;
        imgElement.style.display = 'block';
        imgElement.onerror = () => {
            imgElement.style.display = 'none';
            console.warn(`Изображение для модуля '${module}' не найдено.`);
        };
    } else {
        imgElement.style.display = 'none';
    }
}

async function safeAxiosGet(url) {
    try {
        const response = await axios.get(url);
        console.log(`✅ GET ${url} →`, response.data);
        return response.data;
    } catch (error) {
        console.error(`❌ GET ${url} failed:`, error);
        return { types: [], fillings: [], modules: [], kompl_options: [], frez_options: [], color_options: [], thickness_options: [], facade_types: [], grass_colors: [] };
    }
}

async function updateTypes() {
    const category = document.getElementById('category')?.value || '';
    const data = await safeAxiosGet(`/api/types?category=${encodeURIComponent(category)}`);
    const select = document.getElementById('type');
    if (!select) return;

    select.innerHTML = '';
    if (data.types && data.types.length > 0) {
        data.types.forEach(type => {
            const opt = document.createElement('option');
            opt.value = type;
            opt.textContent = type;
            select.appendChild(opt);
        });
    } else {
        const opt = document.createElement('option');
        opt.value = '';
        opt.textContent = '— нет типов —';
        opt.disabled = true;
        opt.selected = true;
        select.appendChild(opt);
    }
    await updateFillings();
}

async function updateFillings() {
    const category = document.getElementById('category')?.value || '';
    const type = document.getElementById('type')?.value || '';
    const data = await safeAxiosGet(`/api/fillings?category=${encodeURIComponent(category)}&type_val=${encodeURIComponent(type)}`);
    const select = document.getElementById('filling');
    if (!select) return;

    select.innerHTML = '';
    if (data.fillings && data.fillings.length > 0) {
        data.fillings.forEach(filling => {
            const opt = document.createElement('option');
            opt.value = filling;
            opt.textContent = filling;
            select.appendChild(opt);
        });
    } else {
        const opt = document.createElement('option');
        opt.value = '';
        opt.textContent = '— нет наполнений —';
        opt.disabled = true;
        opt.selected = true;
        select.appendChild(opt);
    }
    await updateModules();
}

async function updateModules() {
    const category = document.getElementById('category')?.value || '';
    const type = document.getElementById('type')?.value || '';
    const filling = document.getElementById('filling')?.value || '';
    const data = await safeAxiosGet(`/api/modules?category=${encodeURIComponent(category)}&type_val=${encodeURIComponent(type)}&filling=${encodeURIComponent(filling)}`);
    const select = document.getElementById('module');
    if (!select) return;

    select.innerHTML = '';
    if (data.modules && data.modules.length > 0) {
        data.modules.forEach(module => {
            const opt = document.createElement('option');
            opt.value = module;
            opt.textContent = module;
            select.appendChild(opt);
        });
    } else {
        const opt = document.createElement('option');
        opt.value = '';
        opt.textContent = '— нет модулей —';
        opt.disabled = true;
        opt.selected = true;
        select.appendChild(opt);
    }
    await updateModuleDefaults();
}

async function updateModuleDefaults() {
    const module = document.getElementById('module')?.value || '';
    if (!module) {
        currentModuleDefaults = null;
        updateModuleImage();
        return;
    }

    const data = await safeAxiosGet(`/api/module_defaults?module=${encodeURIComponent(module)}`);
    if (data.error) {
        console.error("Ошибка загрузки настроек модуля:", data.error);
        return;
    }

    currentModuleDefaults = data;

    document.getElementById('height')?.setAttribute('value', data.height);
    document.getElementById('width')?.setAttribute('value', data.width);
    document.getElementById('depth')?.setAttribute('value', data.depth);

    const widthContainer = document.getElementById('width-container');
    if (widthContainer) {
        if (data.width_options && data.width_options.length > 0) {
            widthContainer.innerHTML = `
                <select id="width" onchange="updatePrice()">
                    ${data.width_options.map(w => `<option value="${w}">${w}</option>`).join('')}
                </select>
            `;
        } else {
            widthContainer.innerHTML = `<input type="number" id="width" step="0.1" value="${data.width}" onchange="updatePrice()">`;
        }
    }

    const nishaContainer = document.getElementById('nisha-container');
    if (nishaContainer) {
        if (data.nisha_required) {
            nishaContainer.style.display = 'block';
            const inputContainer = document.getElementById('nisha-input-container');
            if (inputContainer) {
                let html = '';
                if (data.nisha_options && data.nisha_options.length > 0) {
                    html = `<select id="nisha_height" onchange="updatePrice()">
                        ${data.nisha_options.map(n => `<option value="${n}">${n}</option>`).join('')}
                    </select>`;
                } else {
                    html = `<input type="number" id="nisha_height" step="0.1" value="${data.nisha_default || ''}" onchange="updatePrice()">`;
                }
                inputContainer.innerHTML = html;
            }
        } else {
            nishaContainer.style.display = 'none';
        }
    }

    const polkiCountEl = document.getElementById('polki_count');
    if (polkiCountEl) {
        polkiCountEl.value = data.polki_default;
        polkiCountEl.min = data.polki_min;
        polkiCountEl.max = data.polki_max;
    }

    const polkiTypeSelect = document.getElementById('polki_type');
    if (polkiTypeSelect) {
        polkiTypeSelect.innerHTML = '';
        (data.available_polki_types || []).forEach(type => {
            const opt = document.createElement('option');
            opt.value = type;
            opt.textContent = type;
            polkiTypeSelect.appendChild(opt);
        });
    }

    await updateKompl();
    updateModuleImage();
    updatePrice();
}

async function updateKompl() {
    const module = document.getElementById('module')?.value || '';
    const data = await safeAxiosGet(`/api/kompl?module=${encodeURIComponent(module)}`);
    const select = document.getElementById('kompl');
    if (!select) return;

    select.innerHTML = '';
    (data.kompl_options || []).forEach(kompl => {
        const opt = document.createElement('option');
        opt.value = kompl;
        opt.textContent = kompl;
        select.appendChild(opt);
    });
}

async function updateFrez() {
    const collection = document.getElementById('collection')?.value || '';
    const data = await safeAxiosGet(`/api/frez?collection=${encodeURIComponent(collection)}`);
    const select = document.getElementById('frez');
    if (!select) return;

    select.innerHTML = '';
    (data.frez_options || []).forEach(frez => {
        const opt = document.createElement('option');
        opt.value = frez;
        opt.textContent = frez;
        select.appendChild(opt);
    });
    await updateFacadeColors();
    await updateThickness();
}

async function updateFacadeColors() {
    const collection = document.getElementById('collection')?.value || '';
    const data = await safeAxiosGet(`/api/facade_colors?collection=${encodeURIComponent(collection)}`);
    const select = document.getElementById('facade_color');
    if (!select) return;

    select.innerHTML = '';
    (data.color_options || []).forEach(color => {
        const opt = document.createElement('option');
        opt.value = color;
        opt.textContent = color;
        select.appendChild(opt);
    });
    updatePrice();
}

async function updateThickness() {
    const collection = document.getElementById('collection')?.value || '';
    const frez = document.getElementById('frez')?.value || '';
    const data = await safeAxiosGet(`/api/thickness?collection=${encodeURIComponent(collection)}&frez_type=${encodeURIComponent(frez)}`);
    const select = document.getElementById('thickness');
    if (!select) return;

    select.innerHTML = '';
    (data.thickness_options || []).forEach(thickness => {
        const opt = document.createElement('option');
        opt.value = thickness;
        opt.textContent = thickness;
        select.appendChild(opt);
    });
    await updateFacadeTypes();
}

async function updateFacadeTypes() {
    const collection = document.getElementById('collection')?.value || '';
    const frez = document.getElementById('frez')?.value || '';
    const data = await safeAxiosGet(`/api/facade_types?collection=${encodeURIComponent(collection)}&frez_type=${encodeURIComponent(frez)}`);
    const select = document.getElementById('facade_type');
    if (!select) return;

    select.innerHTML = '';
    (data.facade_types || []).forEach(type => {
        const opt = document.createElement('option');
        opt.value = type;
        opt.textContent = type;
        select.appendChild(opt);
    });
    await updateGrassColors();
}

async function updateGrassColors() {
    const facadeType = document.getElementById('facade_type')?.value || '';
    const data = await safeAxiosGet(`/api/grass_colors?facade_type=${encodeURIComponent(facadeType)}`);
    const select = document.getElementById('grass_color');
    if (!select) return;

    select.innerHTML = '';
    if (data.grass_colors && data.grass_colors.length > 0) {
        data.grass_colors.forEach(color => {
            const opt = document.createElement('option');
            opt.value = color;
            opt.textContent = color;
            select.appendChild(opt);
        });
    } else {
        const opt = document.createElement('option');
        opt.value = '';
        opt.textContent = 'Не требуется';
        select.appendChild(opt);
    }
    updatePrice();
}

async function updatePrice() {
    const formData = new FormData();
    const fields = [
        'module', 'color', 'kompl', 'height', 'width', 'depth', 'polki_count', 'polki_type',
        'collection', 'frez', 'facade_color', 'thickness', 'facade_type', 'grass_color'
    ];
    fields.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            let val = el.value || '';
            if (id === 'nisha_height') {
                val = document.getElementById('nisha_height')?.value || '0';
            }
            formData.append(id.replace('frez', 'frez_type').replace('thickness', 'facade_thickness'), val);
        }
    });
    formData.append('nisha_height', document.getElementById('nisha_height')?.value || '0');

    try {
        const response = await axios.post('/api/calculate_price', formData);
        const d = response.data;
        document.getElementById('price_corp').textContent = `${d.module_prices.price_corp.toFixed(2)} руб.`;
        document.getElementById('price_furn').textContent = `${d.module_prices.price_furn.toFixed(2)} руб.`;
        document.getElementById('price_kompl').textContent = `${d.module_prices.price_kompl.toFixed(2)} руб.`;
        document.getElementById('price_polki').textContent = `${d.module_prices.price_polki.toFixed(2)} руб.`;
        document.getElementById('facade_area').textContent = `${d.facade_area.toFixed(2)} м²`;
        document.getElementById('facade_price').textContent = `${d.facade_price.toFixed(2)} руб.`;
        document.getElementById('total_price').textContent = `${d.total_price.toFixed(2)} руб.`;
    } catch (e) {
        console.error("Ошибка расчёта:", e);
    }
}

async function addToCart() {
    const qty = parseInt(document.getElementById('qty')?.value) || 1;
    const totalEl = document.getElementById('total_price')?.textContent || '0';
    const totalNum = parseFloat(totalEl.replace(/[^\d.,-]/g, '').replace(',', '.')) || 0;
    const totalPriceForCart = totalNum * qty;

    const formData = new FormData();
    const mapping = {
        'module': 'module',
        'category': 'category',
        'type': 'type_val',
        'filling': 'filling',
        'kompl': 'kompl_val',
        'height': 'height',
        'width': 'width',
        'depth': 'depth'
    };
    for (let [id, name] of Object.entries(mapping)) {
        const el = document.getElementById(id);
        formData.append(name, el ? el.value : '');
    }
    formData.append('qty', qty);
    formData.append('total_price', totalPriceForCart);

    try {
        await axios.post('/api/add_to_cart', formData);
        await updateCartDisplay();
        await addToFacadeCart();
    } catch (e) {
        console.error("Ошибка добавления в корзину:", e);
    }
}

async function updateCartDisplay() {
    try {
        const data = await axios.get('/api/cart');
        currentCart = data.data.cart || [];
        const content = document.getElementById('cart-content');
        const totalEl = document.getElementById('cart-total');
        if (!content || !totalEl) return;

        if (currentCart.length === 0) {
            content.innerHTML = '<p>Корзина пуста</p>';
            totalEl.textContent = 'Итоговая сумма: 0.00 руб.';
            return;
        }

        let html = `<table><thead><tr>
            <th>Модуль</th><th>Категория</th><th>Тип</th><th>Наполнение</th><th>Комплектация</th>
            <th>В×Ш×Г</th><th>Кол-во</th><th>Цена</th><th>Действие</th>
        </tr></thead><tbody>`;
        let sum = 0;
        currentCart.forEach((item, i) => {
            sum += parseFloat(item.total_price);
            html += `<tr>
                <td>${item.module}</td>
                <td>${item.category}</td>
                <td>${item.type}</td>
                <td>${item.filling}</td>
                <td>${item.kompl}</td>
                <td>${item.height}×${item.width}×${item.depth}</td>
                <td>${item.qty}</td>
                <td>${parseFloat(item.total_price).toFixed(2)} руб.</td>
                <td><button onclick="removeFromCart(${i})">Удалить</button></td>
            </tr>`;
        });
        html += '</tbody></table>';
        content.innerHTML = html;
        totalEl.textContent = `Итоговая сумма: ${sum.toFixed(2)} руб.`;
    } catch (e) {
        console.error("Ошибка обновления корзины:", e);
    }
}

async function removeFromCart(index) {
    try {
        const fd = new FormData();
        fd.append('index', index);
        await axios.post('/api/remove_from_cart', fd);
        await updateCartDisplay();
    } catch (e) {
        console.error("Ошибка удаления:", e);
    }
}

function calculateFacadeSize(formula, height, width, depth) {
    if (!formula || typeof formula !== 'string') return { height: 0, width: 0 };
    let h = 0, w = 0;
    const parts = formula.split(/height_fas\s*=|width_fas\s*=/i);
    const lower = formula.toLowerCase();
    const hIdx = lower.indexOf('height_fas =');
    const wIdx = lower.indexOf('width_fas =');
    if (hIdx !== -1) {
        let end = wIdx !== -1 && wIdx > hIdx ? wIdx : formula.length;
        let expr = formula.substring(hIdx + 12, end).trim().replace(/;+$/, '');
        try { h = eval(expr.replace(/\bheight\b/g, height).replace(/\bwidth\b/g, width).replace(/\bdepth\b/g, depth)); } catch {}
    }
    if (wIdx !== -1) {
        let end = hIdx !== -1 && hIdx > wIdx ? hIdx : formula.length;
        let expr = formula.substring(wIdx + 11, end).trim().replace(/;+$/, '');
        try { w = eval(expr.replace(/\bheight\b/g, height).replace(/\bwidth\b/g, width).replace(/\bdepth\b/g, depth)); } catch {}
    }
    return { height: parseFloat(h) || 0, width: parseFloat(w) || 0 };
}

async function addToFacadeCart() {
    if (!currentModuleDefaults || !currentModuleDefaults.facade_count) return;
    const defaults = currentModuleDefaults;
    const facadeCount = parseInt(defaults.facade_count) || 0;
    if (facadeCount <= 0) return;

    const formulas = [];
    for (let i = 1; i <= facadeCount; i++) {
        const f = defaults[`Размеры ${i} фасада`] || '';
        if (f && f !== "nan") formulas.push(f);
    }
    if (formulas.length === 0) return;

    const grouped = {};
    formulas.forEach(f => grouped[f] = (grouped[f] || 0) + 1);

    const height = parseFloat(document.getElementById('height')?.value) || 0;
    const width = parseFloat(document.getElementById('width')?.value) || 0;
    const depth = parseFloat(document.getElementById('depth')?.value) || 0;
    const nisha = parseFloat(document.getElementById('nisha_height')?.value) || 0;

    for (const [formula, count] of Object.entries(grouped)) {
        const { height: h, width: w } = calculateFacadeSize(formula, height, width, depth);
        const areaOne = (h / 1000) * (w / 1000);
        const totalArea = areaOne * count;

        const fd = new FormData();
        fd.append('module', document.getElementById('module')?.value || '');
        fd.append('collection', document.getElementById('collection')?.value || '');
        fd.append('frez_type', document.getElementById('frez')?.value || '');
        fd.append('facade_color', document.getElementById('facade_color')?.value || '');
        fd.append('facade_thickness', document.getElementById('thickness')?.value || '');
        fd.append('facade_type', document.getElementById('facade_type')?.value || '');
        fd.append('grass_color', document.getElementById('grass_color')?.value || '');
        fd.append('facade_height', h);
        fd.append('facade_width', w);
        fd.append('facade_area', totalArea);
        fd.append('qty', count);
        fd.append('total_price', 0);

        try {
            const res = await axios.post('/api/calculate_price', fd);
            const pricePerM2 = res.data.facade_area > 0 ? res.data.facade_price / res.data.facade_area : 0;
            const total = pricePerM2 * totalArea;
            fd.set('total_price', total);
            await axios.post('/api/add_to_facade_cart', fd);
        } catch (e) {
            console.error("Ошибка добавления фасада:", e);
        }
    }
    await updateFacadeCartDisplay();
}

async function updateFacadeCartDisplay() {
    try {
        const data = await axios.get('/api/facade_cart');
        const facadeCart = data.data.facade_cart || [];
        const content = document.getElementById('facade-cart-content');
        const totalEl = document.getElementById('facade-cart-total');
        if (!content || !totalEl) return;

        if (facadeCart.length === 0) {
            content.innerHTML = '<p>Корзина фасадов пуста</p>';
            totalEl.textContent = 'Итоговая сумма: 0.00 руб.';
            return;
        }

        let html = `<table><thead><tr>
            <th>Модуль</th><th>Коллекция</th><th>Фреза</th><th>Цвет</th><th>Толщ.</th>
            <th>Тип</th><th>Стекло</th><th>Размер</th><th>Пл.</th><th>Кол-во</th><th>Цена</th><th>Действие</th>
        </tr></thead><tbody>`;
        let sum = 0;
        facadeCart.forEach((item, i) => {
            sum += parseFloat(item.total_price);
            html += `<tr>
                <td>${item.module}</td>
                <td>${item.collection}</td>
                <td>${item.frez_type}</td>
                <td>${item.facade_color}</td>
                <td>${item.facade_thickness}</td>
                <td>${item.facade_type}</td>
                <td>${item.grass_color}</td>
                <td>${item.facade_height.toFixed(0)}×${item.facade_width.toFixed(0)}</td>
                <td>${item.facade_area.toFixed(2)} м²</td>
                <td>${item.qty}</td>
                <td>${parseFloat(item.total_price).toFixed(2)} руб.</td>
                <td><button onclick="removeFromFacadeCart(${i})">Удалить</button></td>
            </tr>`;
        });
        html += '</tbody></table>';
        content.innerHTML = html;
        totalEl.textContent = `Итоговая сумма: ${sum.toFixed(2)} руб.`;
    } catch (e) {
        console.error("Ошибка обновления корзины фасадов:", e);
    }
}

async function removeFromFacadeCart(index) {
    try {
        const fd = new FormData();
        fd.append('index', index);
        await axios.post('/api/remove_from_facade_cart', fd);
        await updateFacadeCartDisplay();
    } catch (e) {
        console.error("Ошибка удаления фасада:", e);
    }
}

async function initializeApp() {
    console.log("🚀 Инициализация приложения...");
    try {
        await updateTypes();
        await updateFrez();
        console.log("✅ Инициализация завершена.");
    } catch (e) {
        console.error("❌ Ошибка инициализации:", e);
    }
}

document.addEventListener('DOMContentLoaded', initializeApp);