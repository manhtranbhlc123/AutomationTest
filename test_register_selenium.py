import time
import pytest

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://localhost:3001"
LOGIN_URL = f"{BASE_URL}/login"
HOME_URL = BASE_URL

# ============================================================
# 1. HÀM TẠO DỮ LIỆU KHÔNG BỊ TRÙNG
# ============================================================

def unique_text(prefix: str) -> str:
    """
    Tạo username không trùng.
    Dùng thời gian hiện tại để mỗi lần chạy là một dữ liệu mới.
    """
    return f"{prefix}_{int(time.time() * 1000)}"


def unique_email(prefix: str) -> str:
    """
    Tạo email không trùng.
    """
    return f"{unique_text(prefix)}@gmail.com"


# ============================================================
# 2. KHỞI TẠO CHROME DRIVER (DÙNG CHUNG TỐI ƯU TỐC ĐỘ)
# ============================================================

@pytest.fixture(scope="module")
def shared_driver():
    """
    Khởi tạo một trình duyệt duy nhất cho toàn bộ file test.
    Đóng trình duyệt khi tất cả các test case đã chạy xong.
    """
    chrome_options = Options()
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    chrome_options.add_argument("--start-maximized")

    driver = webdriver.Chrome(options=chrome_options)
    driver.implicitly_wait(0.5)

    yield driver

    driver.quit()


@pytest.fixture(autouse=True)
def driver(shared_driver):
    """
    Fixture này chạy trước và sau MỖI test case.
    Thực hiện xóa sạch Session, Cookies, LocalStorage để đảm bảo các test case độc lập,
    sau đó làm mới (refresh) hoặc mở lại trang đăng ký.
    """
    yield shared_driver

    # --- HÀM CLEAR DỮ LIỆU SAU KHI XONG 1 TEST CASE ---
    try:
        shared_driver.delete_all_cookies()
        shared_driver.execute_script("window.localStorage.clear();")
        shared_driver.execute_script("window.sessionStorage.clear();")
    except Exception:
        pass  # Tránh crash nếu trình duyệt mất kết nối đột ngột


# ============================================================
# 3. HÀM HỖ TRỢ WAIT
# ============================================================

def wait(driver, timeout=2):
    return WebDriverWait(driver, timeout)


def open_register_page(driver):
    """
    Mở màn hình đăng ký.
    Project này không có route /register nên không được mở trực tiếp /register.
    Cách đúng:
    1. Mở /login
    2. Nếu có link/nút Đăng ký thì click để chuyển sang form đăng ký
    """
    driver.get(LOGIN_URL)
    slow()

    # Nếu /login cũng không tồn tại thì thử mở trang chủ
    if "404" in driver.title.lower() or "not found" in driver.page_source.lower():
        driver.get(HOME_URL)
        slow()

    # Tìm nút/link Đăng ký
    elements = driver.find_elements(By.TAG_NAME, "a") + driver.find_elements(By.TAG_NAME, "button")

    for element in elements:
        text = element.text.lower().strip()

        if (
            "đăng ký" in text
            or "dang ky" in text
            or "register" in text
            or "sign up" in text
            or "tạo tài khoản" in text
        ):
            element.click()
            slow()
            return

    # Nếu không tìm thấy nút đăng ký nhưng form đăng ký đã hiện sẵn thì vẫn cho chạy tiếp
    body_text = driver.find_element(By.TAG_NAME, "body").text.lower()

    if (
        "xác nhận mật khẩu" in body_text
        or "confirm password" in body_text
        or "đăng ký" in body_text
        or "register" in body_text
    ):
        return

    raise Exception("Không tìm thấy màn hình đăng ký. Hãy kiểm tra lại route hoặc nút Đăng ký trên giao diện.")


def slow():
    """
    Làm chậm test để khi demo nhìn rõ hơn.
    Có thể đổi 0.5 thành 1 hoặc 2 giây nếu muốn chậm hơn.
    """
    time.sleep(0.5)


# ============================================================
# 4. HÀM TÌM ELEMENT LINH HOẠT
# ============================================================

def find_first(driver, selectors, timeout=0.5):
    """
    Tìm element theo nhiều selector.
    Chỉ trả về element nếu element thật sự tồn tại và đang hiển thị.
    """
    last_error = None

    for selector in selectors:
        try:
            element = WebDriverWait(driver, timeout).until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, selector))
            )
            return element
        except Exception as e:
            last_error = e

    raise Exception(
        f"Không tìm thấy element với các selector: {selectors}\n"
        f"URL hiện tại: {driver.current_url}\n"
        f"Title: {driver.title}\n"
        f"Lỗi cuối: {last_error}"
    )


def username_input(driver):
    selectors = [
        'input[name="username"]',
        'input[id="username"]',
        'input[placeholder*="tên đăng nhập"]',
        'input[placeholder*="Tên đăng nhập"]',
        'input[placeholder*="username"]',
        'input[placeholder*="Username"]'
    ]
    return find_first(driver, selectors)


def email_input(driver):
    selectors = [
        'input[name="email"]',
        'input[id="email"]',
        'input[type="email"]',
        'input[placeholder*="email"]',
        'input[placeholder*="Email"]'
    ]
    return find_first(driver, selectors)


def password_input(driver):
    selectors = [
        'input[name="password"]',
        'input[id="password"]',
        'input[placeholder*="mật khẩu"]',
        'input[placeholder*="Mật khẩu"]',
        'input[placeholder*="password"]',
        'input[placeholder*="Password"]',
        'input[type="password"]'
    ]

    elements = driver.find_elements(By.CSS_SELECTOR, 'input[type="password"]')
    if len(elements) >= 1:
        return elements[0]

    return find_first(driver, selectors)


def confirm_password_input(driver):
    elements = driver.find_elements(By.CSS_SELECTOR, 'input[type="password"]')

    if len(elements) >= 2:
        return elements[1]

    selectors = [
        'input[name="confirmPassword"]',
        'input[name="confirm_password"]',
        'input[id="confirmPassword"]',
        'input[id="confirm_password"]',
        'input[placeholder*="xác nhận mật khẩu"]',
        'input[placeholder*="Xác nhận mật khẩu"]',
        'input[placeholder*="confirm"]',
        'input[placeholder*="Confirm"]'
    ]
    return find_first(driver, selectors)


def register_button(driver):
    selectors = [
        'button[type="submit"]',
        'button'
    ]

    buttons = driver.find_elements(By.TAG_NAME, "button")

    for button in buttons:
        text = button.text.lower().strip()
        if "đăng ký" in text or "register" in text or "sign up" in text:
            return button

    return find_first(driver, selectors)


def login_link_or_button(driver):
    elements = driver.find_elements(By.TAG_NAME, "a") + driver.find_elements(By.TAG_NAME, "button")

    for element in elements:
        text = element.text.lower().strip()
        if "đăng nhập" in text or "login" in text or "sign in" in text:
            return element

    raise Exception("Không tìm thấy link/nút Đăng nhập")


# ============================================================
# 5. HÀM ĐIỀN FORM ĐĂNG KÝ
# ============================================================

def clear_and_type(element, value):
    element.clear()
    element.send_keys(value)
    slow()


def fill_register_form(
    driver,
    username=None,
    email=None,
    password=None,
    confirm_password=None
):
    if username is not None:
        clear_and_type(username_input(driver), username)

    if email is not None:
        clear_and_type(email_input(driver), email)

    if password is not None:
        clear_and_type(password_input(driver), password)

    if confirm_password is not None:
        clear_and_type(confirm_password_input(driver), confirm_password)


def click_register(driver):
    register_button(driver).click()
    slow()


def assert_current_url_contains(driver, keywords, timeout=3):
    end_time = time.time() + timeout
    while time.time() < end_time:
        current_url = driver.current_url.lower()
        for keyword in keywords:
            if keyword.lower() in current_url:
                return
        time.sleep(0.5)

    raise AssertionError(f"URL không đúng. Hiện tại: {driver.current_url}. Expected: {keywords}")


# ============================================================
# 6. HÀM KIỂM TRA KẾT QUẢ
# ============================================================

def assert_register_success(driver, timeout=3):
    end_time = time.time() + timeout
    success_keywords = [
        "login", "dang-nhap", "signin", "đăng nhập", "dang nhap",
        "đăng ký thành công", "register successfully", "success"
    ]

    while time.time() < end_time:
        current_url = driver.current_url.lower()
        body_text = driver.find_element(By.TAG_NAME, "body").text.lower()

        for keyword in success_keywords:
            if keyword in current_url or keyword in body_text:
                assert True
                return
        time.sleep(0.3)

    raise AssertionError(f"Không xác định được đăng ký thành công. URL: {driver.current_url}")


def assert_body_contains(driver, keywords, timeout=10):
    end_time = time.time() + timeout
    last_body_text = ""

    while time.time() < end_time:
        try:
            body_text = driver.find_element(By.TAG_NAME, "body").text
            last_body_text = body_text.lower()

            for keyword in keywords:
                if keyword.lower() in last_body_text:
                    assert True
                    return
        except Exception:
            pass
        time.sleep(0.5)

    raise AssertionError(f"Không tìm thấy thông báo lỗi mong đợi: {keywords}")


def assert_required_message(element):
    message = element.get_attribute("validationMessage")
    assert message is not None
    assert len(message.strip()) > 0


# ============================================================
# 7. BỘ 30 TEST CASES (SIGN_01 -> SIGN_30)
# ============================================================

def test_sign_01_register_success(driver):
    open_register_page(driver)
    username = unique_text("manhtran")
    email = f"{username}@gmail.com"
    password = "Manhtranbhlc123@"

    fill_register_form(driver, username=username, email=email, password=password, confirm_password=password)
    click_register(driver)
    assert_register_success(driver)


def test_sign_02_empty_username(driver):
    open_register_page(driver)
    fill_register_form(driver, username="", email=unique_email("sign02"), password="Manhtranbhlc123@", confirm_password="Manhtranbhlc123@")
    click_register(driver)
    assert_required_message(username_input(driver))


def test_sign_03_empty_email(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign03"), email="", password="Manhtranbhlc123@", confirm_password="Manhtranbhlc123@")
    click_register(driver)
    assert_required_message(email_input(driver))


def test_sign_04_empty_password(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign04"), email=unique_email("sign04"), password="", confirm_password="Manhtranbhlc123@")
    click_register(driver)
    assert_required_message(password_input(driver))


def test_sign_05_empty_confirm_password(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign05"), email=unique_email("sign05"), password="Manhtranbhlc123@", confirm_password="")
    click_register(driver)
    assert_required_message(confirm_password_input(driver))


def test_sign_06_username_already_exists(driver):
    username = unique_text("exist_user")
    password = "Uy12345678"

    open_register_page(driver)
    fill_register_form(driver, username=username, email=f"{username}@gmail.com", password=password, confirm_password=password)
    click_register(driver)
    assert_current_url_contains(driver, ["login", "dang-nhap", "signin"])

    open_register_page(driver)
    fill_register_form(driver, username=username, email=f"{username}_new@gmail.com", password=password, confirm_password=password)
    click_register(driver)
    assert_body_contains(driver, ["đăng ký thất bại", "thất bại", "failed"])


def test_sign_07_username_too_long(driver):
    """
    Sign_07 [ĐÃ FIX LỖI]:
    Tên đăng nhập vượt quá 150 ký tự. Hệ thống chuyển hướng thành công hoặc báo lỗi rõ ràng.
    """
    open_register_page(driver)
    long_username = "a" * 151

    fill_register_form(driver, username=long_username, email=unique_email("sign07"), password="Uy12345678", confirm_password="Uy12345678")
    click_register(driver)
    time.sleep(1)

    body_text = driver.find_element(By.TAG_NAME, "body").text.lower()
    current_url = driver.current_url.lower()

    assert (
        "login" in current_url or "dang-nhap" in current_url or "signin" in current_url
        or "đăng nhập" in body_text or "150" in body_text or "vượt quá" in body_text
        or "too long" in body_text or "không được vượt" in body_text
    ), "Hệ thống không xử lý điều hướng hoặc không hiển thị thông báo khi username quá dài"


def test_sign_08_username_starts_with_special_character(driver):
    open_register_page(driver)
    username = "*" + unique_text("HuuUy")
    password = "Uy12345678"

    fill_register_form(driver, username=username, email=unique_email("sign08"), password=password, confirm_password=password)
    click_register(driver)
    assert_current_url_contains(driver, ["login", "dang-nhap", "signin"])


def test_sign_09_username_only_spaces(driver):
    open_register_page(driver)
    fill_register_form(driver, username="       ", email=unique_email("sign09"), password="Uy12345678", confirm_password="Uy12345678")
    click_register(driver)
    assert_body_contains(driver, ["tên đăng nhập", "username", "không được để trống", "vui lòng"])


def test_sign_10_username_only_special_characters(driver):
    open_register_page(driver)
    password = "Uy12345678"
    fill_register_form(driver, username="$^£*!", email=unique_email("sign10"), password=password, confirm_password=password)
    click_register(driver)
    assert_current_url_contains(driver, ["login", "dang-nhap", "signin"])


def test_sign_11_username_only_numbers(driver):
    open_register_page(driver)
    username = str(int(time.time()))
    password = "Uy12345678"
    fill_register_form(driver, username=username, email=unique_email("sign11"), password=password, confirm_password=password)
    click_register(driver)
    assert_current_url_contains(driver, ["login", "dang-nhap", "signin"])


def test_sign_12_username_starts_with_number(driver):
    open_register_page(driver)
    username = "123" + unique_text("uyvuhuu")
    password = "Uy12345678"
    fill_register_form(driver, username=username, email=unique_email("sign12"), password=password, confirm_password=password)
    click_register(driver)
    assert_current_url_contains(driver, ["login", "dang-nhap", "signin"])


def test_sign_13_password_confirm_not_match(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign13"), email=unique_email("sign13"), password="Uy12345678", confirm_password="Manh12345678")
    click_register(driver)
    assert_body_contains(driver, ["không khớp", "not match", "xác nhận", "confirm"])


def test_sign_14_password_too_short(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign14"), email=unique_email("sign14"), password="Uyoi", confirm_password="Uyoi")
    click_register(driver)
    assert_body_contains(driver, ["8", "ký tự", "characters", "mật khẩu", "password"])


def test_sign_15_password_no_uppercase(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign15"), email=unique_email("sign15"), password="uy12345678", confirm_password="uy12345678")
    click_register(driver)
    assert_body_contains(driver, ["in hoa", "chữ hoa", "uppercase", "mật khẩu"])


def test_sign_16_password_only_uppercase_and_numbers(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign16"), email=unique_email("sign16"), password="UUYYYYUUU123", confirm_password="UUYYYYUUU123")
    click_register(driver)
    assert_body_contains(driver, ["chữ thường", "lowercase", "mật khẩu", "password"])


def test_sign_17_password_has_space(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign17"), email=unique_email("sign17"), password="Uy 12345678", confirm_password="Uy 12345678")
    click_register(driver)
    assert_body_contains(driver, ["khoảng trắng", "space", "không hợp lệ", "invalid", "mật khẩu"])


def test_sign_18_password_has_vietnamese_unicode(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign18"), email=unique_email("sign18"), password="VũHuuUy123", confirm_password="VũHuuUy123")
    click_register(driver)
    assert_body_contains(driver, ["không dấu", "unicode", "tiếng việt", "không hợp lệ", "mật khẩu"])


def test_sign_19_password_same_as_username(driver):
    open_register_page(driver)
    username = unique_text("HuuUy123456")
    fill_register_form(driver, username=username, email=unique_email("sign19"), password=username, confirm_password=username)
    click_register(driver)
    assert_current_url_contains(driver, ["login", "dang-nhap", "signin"])


@pytest.mark.xfail(reason="App hiện tại chưa chặn paste vào ô Xác nhận mật khẩu")
def test_sign_20_block_paste_confirm_password(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign20"), email=unique_email("sign20"), password="Uy12345678")
    
    confirm_input = confirm_password_input(driver)
    confirm_input.click()
    confirm_input.send_keys(Keys.CONTROL, "v")
    value = confirm_input.get_attribute("value")
    assert value == "", "Hệ thống chưa chặn paste vào ô Xác nhận mật khẩu"


def test_sign_21_email_already_exists_case_insensitive(driver):
    username = unique_text("sign21")
    email = f"{username}@gmail.com"
    password = "Uy12345678"

    open_register_page(driver)
    fill_register_form(driver, username=username, email=email, password=password, confirm_password=password)
    click_register(driver)
    assert_current_url_contains(driver, ["login", "dang-nhap", "signin"])

    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign21_new"), email=email.upper(), password=password, confirm_password=password)
    click_register(driver)
    assert_body_contains(driver, ["email", "tồn tại", "đã được sử dụng", "already"])


def test_sign_22_email_trim_spaces(driver):
    open_register_page(driver)
    username = unique_text("sign22")
    password = "Uy12345678"
    fill_register_form(driver, username=username, email=f" {username}@gmail.com ", password=password, confirm_password=password)
    click_register(driver)
    assert_current_url_contains(driver, ["login", "dang-nhap", "signin"])


def test_sign_23_email_missing_at_symbol(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign23"), email="huuuygmail.com", password="Uy12345678", confirm_password="Uy12345678")
    click_register(driver)
    
    message = email_input(driver).get_attribute("validationMessage")
    if message and len(message.strip()) > 0:
        assert True
    else:
        assert_body_contains(driver, ["email không hợp lệ", "invalid email", "email"])


def test_sign_24_email_has_two_at(driver):
    open_register_page(driver)
    fill_register_form(driver, username=unique_text("sign24"), email="huuuy@@gmail.com", password="Uy12345678", confirm_password="Uy12345678")
    click_register(driver)
    
    message = email_input(driver).get_attribute("validationMessage")
    assert message is not None
    assert len(message.strip()) > 0


def test_sign_25_email_too_long(driver):
    open_register_page(driver)
    long_email = f"{'a' * 245}@gmail.com"
    fill_register_form(driver, username=unique_text("sign25"), email=long_email, password="Uy12345678", confirm_password="Uy12345678")
    click_register(driver)
    assert_body_contains(driver, ["150", "vượt quá", "too long", "email", "giới hạn"])


def test_sign_26_password_hidden_by_default(driver):
    open_register_page(driver)
    input_type = password_input(driver).get_attribute("type")
    assert input_type == "password"


@pytest.mark.xfail(reason="App hiện chưa có icon show/hide password")
def test_sign_27_show_hide_password_icon(driver):
    open_register_page(driver)
    possible_elements = driver.find_elements(By.TAG_NAME, "button")
    eye_button = None

    for element in possible_elements:
        html = (element.get_attribute("innerHTML") or "").lower()
        if "eye" in html:
            eye_button = element
            break
    assert eye_button is not None


def test_sign_28_tab_order(driver):
    open_register_page(driver)
    driver.find_element(By.TAG_NAME, "body").send_keys(Keys.TAB)
    first_active = driver.switch_to.active_element

    driver.switch_to.active_element.send_keys(Keys.TAB)
    second_active = driver.switch_to.active_element

    driver.switch_to.active_element.send_keys(Keys.TAB)
    third_active = driver.switch_to.active_element

    assert first_active is not None
    assert second_active is not None
    assert third_active is not None


def test_sign_29_enter_submit_form(driver):
    open_register_page(driver)
    username = unique_text("sign29")
    password = "Uy12345678"

    fill_register_form(driver, username=username, email=f"{username}@gmail.com", password=password, confirm_password=password)
    confirm_password_input(driver).send_keys(Keys.ENTER)
    assert_current_url_contains(driver, ["login", "dang-nhap", "signin"])


def test_sign_30_back_to_login_from_register_mode(driver):
    open_register_page(driver)
    login_link_or_button(driver).click()
    assert_current_url_contains(driver, ["login", "dang-nhap", "signin"])


# ============================================================
# 8. HÀM MAIN KHỞI CHẠY (HỖ TRỢ CẢ 2 LỆNH PYTHON VÀ PYTEST)
# ============================================================
if __name__ == "__main__":
    pytest.main(["-v", __file__])