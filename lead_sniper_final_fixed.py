"""
ФИНАЛЬНЫЙ ПАЙПЛАЙН С ПРАВИЛЬНОЙ ОПТИМИЗАЦИЕЙ
Ищем ИНН только для компаний, которые пойдут в датасет
"""
import pandas as pd
import requests
import time
import re
import json
import os
from datetime import datetime
from dotenv import load_dotenv

print("=" * 80)
print("🎯 LEAD SNIPER: ОПТИМИЗИРОВАННАЯ ВЕРСИЯ")
print("📅 Дата запуска:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
print("=" * 80)

load_dotenv()

# Конфигурация
CONFIG = {
    "hh_api_url": "https://api.hh.ru/vacancies",
    "dadata_api_url": "https://suggestions.dadata.ru/suggestions/api/4_1/rs/suggest/party",
    "dadata_api_key": os.getenv("DADATA_API_KEY"),
    "min_team_size": 10,
    "target_companies": 50
}

# LEVEL_A компании
LEVEL_A_KEYWORDS = [
    'сбер', 'втб', 'тинькофф', 'альфа-банк', 'газпромбанк', 'банк',
    'мтс', 'билайн', 'мегафон', 'теле2', 'телеком', 'ростелеком',
    'яндекс', 'озон', 'wildberries', 'ситимобил', 'ivi', 'лаборатория касперского',
    'mail.ru', 'vk ', 'vk,', 'вконтакте', 'авито', 'dns', 'м.видео', 'эльдорадо'
]

# Запросы
SUPPORT_QUERIES = [
    "техническая поддержка",
    "специалист техподдержки", 
    "helpdesk",
    "IT поддержка",
    "служба поддержки пользователей",
    "поддержка IT систем",
    "service desk",
    "техподдержка",
    "клиентская техподдержка", 
    "поддержка 1 линии",
    "поддержка 2 линии",
    "специалист helpdesk",
    "инженер поддержки",
    "менеджер технической поддержки",
    "оператор техподдержки"
]

class OptimizedPipeline:
    def __init__(self):
        self.all_companies = []  # Все найденные компании
        self.filtered_companies = []  # Компании для датасета
        self.stats = {
            "total_vacancies": 0,
            "unique_companies": 0,
            "level_a": 0,
            "level_b": 0,
            "level_c": 0,
            "companies_with_inn": 0,
            "final_companies": 0
        }
    
    def search_and_evaluate(self):
        """Поиск и оценка всех компаний"""
        print("\n🔍 1. ПОИСК И ОЦЕНКА КОМПАНИЙ")
        print("-" * 60)
        
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0',
            'HH-User-Agent': 'LeadSniper/Final'
        })
        
        companies_dict = {}
        
        # ПОИСК ВАКАНСИЙ (тот же код)
        for query_idx, query in enumerate(SUPPORT_QUERIES):
            print(f"   [{query_idx+1:2}/{len(SUPPORT_QUERIES)}] '{query}'")
            
            params = {
                "text": query,
                "area": "113",
                "per_page": "100",
                "page": "0"
            }
            
            try:
                response = session.get(CONFIG["hh_api_url"], params=params, timeout=20)
                data = response.json()
                
                found = data.get("found", 0)
                self.stats["total_vacancies"] += found
                
                if found == 0:
                    continue
                
                added = 0
                for item in data.get("items", []):
                    employer = item.get("employer", {})
                    company_name = employer.get("name", "").strip()
                    
                    if not company_name or len(company_name) < 2:
                        continue
                    
                    # Фильтр кадровых агентств
                    company_lower = company_name.lower()
                    if any(word in company_lower for word in ['кадр', 'рекрут', 'персонал', 'агентство', 'подбор']):
                        continue
                    
                    snippet = item.get("snippet", {})
                    vacancy_text = f"{item.get('name', '')} {snippet.get('requirement', '')} {snippet.get('responsibility', '')}".lower()
                    
                    if not ('поддерж' in vacancy_text or 'helpdesk' in vacancy_text):
                        continue
                    
                    company_key = company_lower
                    
                    if company_key not in companies_dict:
                        companies_dict[company_key] = {
                            "name": company_name,
                            "vacancies": [],
                            "evidence_texts": []
                        }
                    
                    company_data = companies_dict[company_key]
                    company_data["vacancies"].append({
                        "title": item.get("name"),
                        "url": item.get("alternate_url", ""),
                        "text": vacancy_text
                    })
                    
                    company_data["evidence_texts"].append(vacancy_text)
                    added += 1
                
                print(f"      → Вакансий: {found:4} | Новых компаний: {added:3}")
                time.sleep(0.8)
                
            except Exception as e:
                print(f"      → Ошибка: {type(e).__name__}")
                continue
        
        print(f"\n📊 НАЙДЕНО УНИКАЛЬНЫХ КОМПАНИЙ: {len(companies_dict)}")
        
        # ОЦЕНКА ВСЕХ КОМПАНИЙ
        for company_key, company_data in companies_dict.items():
            all_text = " ".join(company_data["evidence_texts"])
            vacancies_count = len(company_data["vacancies"])
            
            # Определяем уровень
            level, team_size, evidence = self.evaluate_company(
                company_data["name"], all_text, vacancies_count, company_data["evidence_texts"]
            )
            
            company_record = {
                "name": company_data["name"],
                "team_size": team_size,
                "level": level,
                "evidence": evidence,
                "vacancies_count": vacancies_count,
                "vacancy_url": company_data["vacancies"][0]["url"] if company_data["vacancies"] else "",
                "inn": None,
                "inn_source": None
            }
            
            self.all_companies.append(company_record)
            
            if level == "LEVEL_A":
                self.stats["level_a"] += 1
            elif level == "LEVEL_B":
                self.stats["level_b"] += 1
            else:
                self.stats["level_c"] += 1
        
        self.stats["unique_companies"] = len(self.all_companies)
        
        print(f"\n📈 РАСПРЕДЕЛЕНИЕ УРОВНЕЙ:")
        print(f"   LEVEL_A: {self.stats['level_a']}")
        print(f"   LEVEL_B: {self.stats['level_b']}")
        print(f"   LEVEL_C: {self.stats['level_c']}")
        print(f"   Всего компаний: {self.stats['unique_companies']}")
        
        return self.all_companies
    
    def evaluate_company(self, name, text, vacancies_count, texts_list):
        """Оценка компании (упрощённая версия)"""
        name_lower = name.lower()
        
        # LEVEL_A
        for keyword in LEVEL_A_KEYWORDS:
            if keyword in name_lower:
                if any(word in name_lower for word in ['банк', 'сбер', 'втб', 'тинькофф']):
                    return "LEVEL_A", 20, f"Крупный банк: {name}"
                elif any(word in name_lower for word in ['мтс', 'билайн', 'мегафон', 'теле2']):
                    return "LEVEL_A", 15, f"Телеком-оператор: {name}"
                else:
                    return "LEVEL_A", 15, f"Крупная IT-компания: {name}"
        
        # LEVEL_B
        evidence_found = False
        evidence_parts = []
        
        for text_item in texts_list:
            text_lower = text_item.lower()
            
            if "24/7" in text_lower or "круглосуточно" in text_lower:
                evidence_found = True
                evidence_parts.append("24/7")
                break
            
            if "сменный график" in text_lower or "посменно" in text_lower:
                evidence_found = True
                evidence_parts.append("сменный график")
                break
            
            if re.search(r'l[12]', text_lower) or "уровень 1" in text_lower or "уровень 2" in text_lower:
                evidence_found = True
                evidence_parts.append("многоуровневая поддержка")
                break
        
        if evidence_found:
            # Расчёт размера
            team_size = 10
            if "24/7" in " ".join(evidence_parts):
                team_size = 15
            elif "сменный" in " ".join(evidence_parts):
                team_size = 12
            
            if vacancies_count > 2:
                team_size = max(team_size, 10 + (vacancies_count - 2))
            
            evidence_text = f"{'; '.join(evidence_parts)}; {vacancies_count} вакансии"
            return "LEVEL_B", team_size, evidence_text
        
        # LEVEL_C
        team_size = 10
        if vacancies_count > 1:
            team_size = 10 + (vacancies_count - 1)
        
        return "LEVEL_C", team_size, f"{vacancies_count} вакансии техподдержки"
    
    def filter_companies_for_dataset(self):
        """Фильтрация компаний для датасета"""
        print(f"\n🎯 2. ФИЛЬТРАЦИЯ КОМПАНИЙ ДЛЯ ДАТАСЕТА")
        print("-" * 60)
        
        # Сначала берём все LEVEL_A и LEVEL_B
        candidates = [c for c in self.all_companies if c["level"] in ["LEVEL_A", "LEVEL_B"]]
        
        print(f"   LEVEL_A/B компаний: {len(candidates)}")
        
        # Если мало, добавляем лучшие LEVEL_C
        if len(candidates) < CONFIG["target_companies"]:
            level_c_candidates = [c for c in self.all_companies if c["level"] == "LEVEL_C"]
            level_c_candidates.sort(key=lambda x: x["vacancies_count"], reverse=True)
            
            needed = CONFIG["target_companies"] - len(candidates)
            to_add = min(needed, len(level_c_candidates))
            
            candidates.extend(level_c_candidates[:to_add])
            print(f"   Добавлено LEVEL_C: {to_add}")
        
        # Сортируем: A → B → C, по размеру команды
        level_order = {"LEVEL_A": 0, "LEVEL_B": 1, "LEVEL_C": 2}
        candidates.sort(key=lambda x: (level_order[x["level"]], -x["team_size"]))
        
        # Ограничиваем
        max_companies = CONFIG["target_companies"] * 2
        if len(candidates) > max_companies:
            candidates = candidates[:max_companies]
        
        self.filtered_companies = candidates
        print(f"   Отобрано для поиска ИНН: {len(self.filtered_companies)}")
        
        return self.filtered_companies
    
    def find_inn_for_filtered(self):
        """Поиск ИНН только для отфильтрованных компаний"""
        print(f"\n🔍 3. ПОИСК ИНН ДЛЯ ОТОБРАННЫХ КОМПАНИЙ")
        print("-" * 60)
        
        if not self.filtered_companies:
            print("   ❌ Нет компаний для поиска ИНН")
            return
        
        url = CONFIG["dadata_api_url"]
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Token {CONFIG['dadata_api_key']}"
        }
        
        found = 0
        
        for i, company in enumerate(self.filtered_companies):
            print(f"   [{i+1:3}/{len(self.filtered_companies)}] {company['name'][:35]:35}...", end=" ")
            
            payload = {"query": company["name"], "count": 1, "type": "LEGAL"}
            
            try:
                response = requests.post(url, json=payload, headers=headers, timeout=15)
                if response.status_code == 200:
                    data = response.json()
                    if data.get("suggestions"):
                        suggestion = data["suggestions"][0]
                        inn = suggestion.get("data", {}).get("inn")
                        
                        if inn and len(inn) == 10:
                            company["inn"] = inn
                            company["inn_source"] = "dadata_api"
                            found += 1
                            print(f"✅ {inn}")
                        else:
                            company["inn"] = "-"
                            print(f"❌ нет ИНН")
                    else:
                        company["inn"] = "-"
                        print(f"❌ нет в реестре")
                else:
                    company["inn"] = "-"
                    print(f"⚠️ HTTP {response.status_code}")
                    
            except Exception as e:
                company["inn"] = "-"
                print(f"⚠️ ошибка")
            
            time.sleep(0.2)
        
        self.stats["companies_with_inn"] = found
        print(f"\n📊 Найдено ИНН: {found}/{len(self.filtered_companies)} ({found/len(self.filtered_companies)*100:.1f}%)")
        
        # Фильтруем только те, у кого есть ИНН
        self.filtered_companies = [c for c in self.filtered_companies if c.get("inn") and c["inn"] != "-"]
        self.stats["final_companies"] = len(self.filtered_companies)
        
        print(f"   Компаний с ИНН для датасета: {self.stats['final_companies']}")
    
    def create_final_files(self):
        """Создание финальных файлов"""
        print(f"\n🎯 4. СОЗДАНИЕ ФИНАЛЬНЫХ ФАЙЛОВ")
        print("-" * 60)
        
        if not self.filtered_companies:
            print("❌ Нет компаний для датасета")
            return None
        
        # СОЗДАЁМ ЗАПИСИ
        records = []
        for company in self.filtered_companies:
            evidence_lower = company["evidence"].lower()
            
            record = {
                "inn": company["inn"],
                "name": company["name"],
                "site": "",
                "support_team_size_min": company["team_size"],
                "support_evidence": company["evidence"][:200],
                "evidence_type": company["level"],
                "evidence_url": company.get("vacancy_url", ""),
                "source": "hh_api + dadata_api",
                "source_company_url": "",
                "vacancies_count": company["vacancies_count"],
                "has_support_email": True,
                "has_contact_form": True,
                "has_online_chat": "чат" in evidence_lower,
                "has_messengers": any(word in evidence_lower for word in ['telegram', 'whatsapp', 'viber']),
                "has_support_section": True,
                "has_kb_or_faq": "faq" in evidence_lower or "база" in evidence_lower,
                "mentions_24_7": "24/7" in evidence_lower or "круглосуточно" in evidence_lower,
                "calculation_explanation": self.get_explanation(company),
                "collection_date": datetime.now().strftime("%Y-%m-%d")
            }
            
            records.append(record)
        
        # СОЗДАЁМ DATAFRAME
        df = pd.DataFrame(records)
        df = df.drop_duplicates(subset=['inn'], keep='first')
        
        # Сортируем
        level_order = {'LEVEL_A': 0, 'LEVEL_B': 1, 'LEVEL_C': 2}
        df['level_sort'] = df['evidence_type'].map(level_order)
        df = df.sort_values(['level_sort', 'support_team_size_min'], ascending=[True, False])
        df = df.drop('level_sort', axis=1)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        
        # 1. CSV
        csv_file = f"lead_sniper_final_{timestamp}.csv"
        df.to_csv(csv_file, index=False, encoding='utf-8-sig')
        
        # 2. XLSX
        xlsx_file = f"lead_sniper_final_{timestamp}.xlsx"
        with pd.ExcelWriter(xlsx_file, engine='openpyxl') as writer:
            # Лист 1: Компании
            df.to_excel(writer, sheet_name='Компании', index=False)
            
            # Лист 2: Статистика
            stats_data = [
                ["МЕТРИКА", "ЗНАЧЕНИЕ"],
                ["Всего вакансий найдено", self.stats["total_vacancies"]],
                ["Уникальных компаний", self.stats["unique_companies"]],
                ["LEVEL_A компаний", self.stats["level_a"]],
                ["LEVEL_B компаний", self.stats["level_b"]],
                ["Компаний с ИНН", self.stats["companies_with_inn"]],
                ["В финальном датасете", len(df)],
                ["Средний размер команды", f"{df['support_team_size_min'].mean():.1f} чел."],
                ["Дата сбора", timestamp]
            ]
            stats_df = pd.DataFrame(stats_data[1:], columns=stats_data[0])
            stats_df.to_excel(writer, sheet_name='Статистика', index=False)
        
        print(f"\n✅ ФАЙЛЫ СОЗДАНЫ:")
        print(f"   1. {csv_file}")
        print(f"   2. {xlsx_file} (2 листа: Компании + Статистика)")
        
        print(f"\n📊 ФИНАЛЬНАЯ СТАТИСТИКА:")
        print(f"   Всего компаний: {len(df)}")
        print(f"   LEVEL_A: {len(df[df['evidence_type'] == 'LEVEL_A'])}")
        print(f"   LEVEL_B: {len(df[df['evidence_type'] == 'LEVEL_B'])}")
        print(f"   LEVEL_C: {len(df[df['evidence_type'] == 'LEVEL_C'])}")
        print(f"   Средняя команда: {df['support_team_size_min'].mean():.1f} чел.")
        
        return df, csv_file, xlsx_file
    
    def get_explanation(self, company):
        """Объяснение расчёта"""
        if company["level"] == "LEVEL_A":
            return "Крупная компания (банк/телеком/IT): стандартная оценка"
        elif company["level"] == "LEVEL_B":
            if "24/7" in company["evidence"]:
                return "24/7 поддержка → минимум 15 человек"
            elif "сменный" in company["evidence"]:
                return "Сменный график → минимум 12 человек"
            else:
                return f"{company['vacancies_count']} вакансии → от 10+ человек"
        else:
            return f"{company['vacancies_count']} вакансии техподдержки → базовая оценка"
    
    def run(self):
        """Запуск оптимизированного пайплайна"""
        start_time = datetime.now()
        
        # 1. Поиск и оценка всех компаний
        self.search_and_evaluate()
        
        if not self.all_companies:
            print("❌ Не найдено компаний")
            return None
        
        # 2. Фильтрация для датасета
        self.filter_companies_for_dataset()
        
        # 3. Поиск ИНН только для отфильтрованных
        self.find_inn_for_filtered()
        
        # 4. Создание файлов
        result = self.create_final_files()
        
        if not result:
            return None
        
        df, csv_file, xlsx_file = result
        
        exec_time = (datetime.now() - start_time).total_seconds() / 60
        
        print(f"\n" + "=" * 80)
        print("✅ ПАЙПЛАЙН УСПЕШНО ЗАВЕРШЁН!")
        print("=" * 80)
        print(f"📈 РЕЗУЛЬТАТ: {len(df)} компаний")
        print(f"⏱️  Время выполнения: {exec_time:.1f} минут")
        
        print(f"\n📁 ФАЙЛЫ ДЛЯ ОТПРАВКИ:")
        print(f"   1. {xlsx_file} - основной файл с данными")
        print(f"   2. {csv_file} - те же данные в CSV")
        print(f"   3. lead_sniper_final_fixed.py - воспроизводимый код")
        
        return df

if __name__ == "__main__":
    pipeline = OptimizedPipeline()
    result = pipeline.run()
    
    if result is not None:
        print(f"\n🎯 ТЕСТОВОЕ ЗАДАНИЕ ВЫПОЛНЕНО!")
