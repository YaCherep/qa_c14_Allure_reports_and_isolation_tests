import os
import pytest
import requests
import allure
import random
from dotenv import load_dotenv
from api_client import CourierAPIClient
from models import CourierModel

load_dotenv()


@pytest.fixture(scope="session")
def client():
    base_url = os.getenv("API_BASE_URL", "http://127.0.0.1:5001/api")
    token = os.getenv("AUTH_TOKEN", "test_token_123")
    return CourierAPIClient(base_url, token)


@pytest.fixture
def new_courier_data():
    return {
        "first_name": "Мария",
        "last_name": "Сидорова",
        "phone": "+79997654321"
    }


@pytest.mark.usefixtures("fake_server")
class TestCourierClient:

    # --- Позитивные тесты ---

    def test_get_courier_by_id(self, client):
        """Получение курьера — проверка через pydantic-модель."""
        
        with allure.step("Создание тестового курьера"):
            courier_data = {
            "first_name": "Тестовый",
            "last_name": "Курьер",
            "phone": "+79991234567"
        }
            created_courier = client.create_courier(courier_data)
            courier_id = created_courier["id"]

        with allure.step("Получение созданного курьера по ID"):
            courier = client.get_courier_by_id(courier_id)
            allure.attach(
            str({"id": courier_id}),
            name="Request body",
            attachment_type=allure.attachment_type.JSON
        )
            allure.attach(
            str(courier),
            name="Server response",
            attachment_type=allure.attachment_type.JSON
        )

        with allure.step("Валидация ответа через pydantic‑модель"):
            validated = CourierModel(**courier)

        with allure.step("Проверка ID курьера"):
            assert validated.id == courier_id

        with allure.step("Проверка имени курьера"):
            assert validated.first_name == "Тестовый"

        with allure.step("Удаление тестового курьера"):
            client.delete_courier(courier_id)

        with allure.step("Проверка, что курьер недоступен после удаления"):
            with pytest.raises(requests.exceptions.HTTPError):
                client.get_courier_by_id(courier_id)  

    def test_create_courier(self, client, new_courier_data):
        """Создание курьера — проверка через pydantic-модель."""

        with allure.step("Подготовка уникальных данных"):
            import random
            unique_phone = f"+7999{random.randint(1000000, 9999999)}"
            courier_data = {
            "first_name": new_courier_data["first_name"],
            "last_name": new_courier_data["last_name"],
            "phone": unique_phone
        }

        with allure.step("Отправка запроса на создание курьера"):
            result = client.create_courier(courier_data)
            allure.attach(
            str(courier_data),
            name="Request body",
            attachment_type=allure.attachment_type.JSON
        )
            allure.attach(
            str(result),
            name="API response",
            attachment_type=allure.attachment_type.JSON
        )

        with allure.step("Валидация схемы ответа через model_validate()"):
            validated = CourierModel.model_validate(result)

        with allure.step("Проверка конкретных значений через assert"):
            assert validated.first_name == courier_data["first_name"]
            assert isinstance(validated.id, int)

        with allure.step("Очистка: удаление созданного курьера"):
            client.delete_courier(validated.id) 


    def test_update_courier(self, client):
        """Обновление имени курьера."""

        with allure.step("Создание тестового курьера для обновления"):
            initial_data = {
            "first_name": "Исходный",
            "last_name": "Имя",
            "phone": "+79998765432"
        }
            created_courier = client.create_courier(initial_data)
            courier_id = created_courier["id"]

        with allure.step("Подготовка данных для обновления курьера"):
            update_data = {"first_name": "Обновлённый"}
            allure.attach(
            str(update_data),
            name="Update request body",
            attachment_type=allure.attachment_type.JSON
        )

        with allure.step("Отправка запроса на обновление курьера"):
            updated = client.update_courier(courier_id, update_data)
            allure.attach(
            str(updated),
            name="Server response",
            attachment_type=allure.attachment_type.JSON
        )

        with allure.step("Проверка обновлённого имени курьера"):
            assert updated["first_name"] == "Обновлённый"

        with allure.step("Удаление тестового курьера"):
            client.delete_courier(courier_id) 


    def test_delete_courier(self, client):
        """Удаление курьера и проверка, что он больше не доступен."""
        with allure.step("Создание тестового курьера для удаления"):
            courier_data = {
            "first_name": "ДляУдаления",
            "last_name": "Курьер",
            "phone": "+79995554433"
        }
            created_courier = client.create_courier(courier_data)
            courier_id = created_courier["id"]

        with allure.step("Отправка запроса на удаление курьера"):
            client.delete_courier(courier_id)
            allure.attach(
            str({"id": courier_id}),
            name="Delete request body",
            attachment_type=allure.attachment_type.JSON
        )

        with allure.step("Попытка получить удалённого курьера — ожидается ошибка 404"):
            with pytest.raises(requests.exceptions.HTTPError) as exc_info:
                client.get_courier_by_id(courier_id)
                allure.attach(
                str(exc_info.value.response.text),
                name="Error response",
                attachment_type=allure.attachment_type.JSON
            )

        with allure.step("Проверка, что получена ожидаемая HTTP‑ошибка"):
            pass 


    # --- Негативные тесты ---

    def test_create_courier_without_required_field(self, client):
        """Создание без first_name — ошибка 400."""
        with allure.step("Подготовка данных без обязательного поля first_name"):
            invalid_data = {"last_name": "Безымянный"}
            allure.attach(
            str(invalid_data),
            name="Invalid request body",
            attachment_type=allure.attachment_type.JSON
        )

        with allure.step("Отправка запроса на создание курьера с некорректными данными"):
            with pytest.raises(requests.exceptions.HTTPError) as exc_info:
                client.create_courier(invalid_data)
                allure.attach(
                str(exc_info.value.response.text),
                name="Error response",
                attachment_type=allure.attachment_type.JSON
            )

        with allure.step("Подтверждение получения HTTP‑ошибки 400"):
            assert exc_info.value.response.status_code == 400 

    def test_update_nonexistent_courier(self, client):
        """Обновление несуществующего курьера — ошибка 404."""
        nonexistent_id = 99999 + random.randint(1, 1000)

        with allure.step("Подготовка данных для обновления несуществующего курьера"):
            update_data = {"first_name": "Призрак"}
            allure.attach(
            str(update_data),
            name="Update request body",
            attachment_type=allure.attachment_type.JSON
        )

        with allure.step("Отправка запроса на обновление несуществующего курьера"):
            with pytest.raises(requests.exceptions.HTTPError) as exc_info:
                client.update_courier(nonexistent_id, update_data)
                allure.attach(
                str(exc_info.value.response.text),
                name="Error response",
                attachment_type=allure.attachment_type.JSON
            )

        with allure.step("Подтверждение получения HTTP‑ошибки 404"):
            assert exc_info.value.response.status_code == 404 

    # --- Тесты на обработку исключений ---
    def test_client_connection_error(self, client):
        """Проверка обработки ошибки подключения к серверу (ConnectionError)."""

        with allure.step("Подготовка некорректного URL для имитации ошибки подключения"):
            client.base_url = "http://invalid-url-that-does-not-exist:8080/api"

        with allure.step("Попытка выполнить запрос к недоступному серверу"):
            with pytest.raises(requests.exceptions.ConnectionError) as exc_info:
                client.get_courier_by_id(1)

        with allure.step("Проверка текста исключения"):
            assert "Cannot connect to server" in str(exc_info.value) or "Connection refused" in str(exc_info.value) 

    def test_client_http_error_with_raise_for_status(self, client):
        """Проверка обработки HTTPError после вызова raise_for_status() в API‑клиенте."""

        with allure.step("Создание тестового курьера для последующего удаления"):
            courier_data = {
            "first_name": "ДляУдаления",
            "last_name": "Курьер",
            "phone": "+79995554433"
        }
            created_courier = client.create_courier(courier_data)
            courier_id = created_courier["id"]

        with allure.step("Удаление курьера — подготовка к проверке ошибки 404"):
            client.delete_courier(courier_id)

        with allure.step("Попытка получить удалённого курьера — ожидается HTTPError"):
            with pytest.raises(requests.exceptions.HTTPError) as exc_info:
                client.get_courier_by_id(courier_id)

        with allure.step("Проверка статуса ошибки (404) и текста исключения"):
            assert exc_info.value.response.status_code == 404
            assert "404 Client Error" in str(exc_info.value)
            assert f"Courier with ID {courier_id} not found" in str(exc_info.value) 
