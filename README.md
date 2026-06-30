# Команды управления сервером

## Запуск
```powershell
cd C:\Users\rymab\OneDrive\Рабочий стол\bybitbot\image-restoration
docker compose up -d
docker compose -p projectservices up -d
```

## Проверка статуса
```powershell
docker compose ps
```
Все 5 контейнеров должны показать `Up` и `healthy`.

## Остановка
```powershell
docker compose down
```

## Пересборка после изменения кода
```powershell
# Пересобрать конкретный сервис
docker compose up --build api_gateway -d
docker compose up --build ml_worker -d

# После пересборки api_gateway — обязательно перезапустить nginx
docker compose restart nginx
```

## Логи (если что-то пошло не так)
```powershell
docker compose logs api_gateway
docker compose logs ml_worker
docker compose logs nginx
docker compose logs postgres
```

## Адреса
- Сайт:    http://localhost
- Swagger: http://localhost/docs
- Health:  http://localhost/health

## Важно
- `docker compose down` — останавливает контейнеры, данные сохраняются
- `docker compose down -v` — останавливает И удаляет все данные БД и файлы
