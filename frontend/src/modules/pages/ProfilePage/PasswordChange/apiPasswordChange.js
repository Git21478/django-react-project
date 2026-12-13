import api from "../../../../api";

export const changePassword = (
  oldPassword,
  newPassword1,
  newPassword2,
  navigate,
) => {
  if (oldPassword === newPassword1) {
    alert(
      "Ошибка. Поле старого пароля и поле нового пароля не должны совпадать.",
    );
  } else if (newPassword1 !== newPassword2) {
    alert(
      "Ошибка. Поле нового пароля и поле подтверждения пароля должны совпадать.",
    );
  } else {
    api
      .put("password-change/", {
        old_password: oldPassword,
        new_password: newPassword1,
      })
      .then((res) => {
        if (res.status === 200) {
          navigate("/profile");
        } else alert("Ошибка при попытке изменения пароля.");
      })
      .catch((error) => {
        const data = error.response?.data;
        const detail =
          data?.detail ||
          (data && typeof data === "object"
            ? Object.values(data).flat()[0]
            : null);
        alert(detail || "Ошибка при попытке изменения пароля.");
      });
  }
};
