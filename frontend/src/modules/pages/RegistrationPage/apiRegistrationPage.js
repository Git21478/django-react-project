import api from "../../../api";

export const register = (
  e,
  email,
  username,
  password,
  confirmPassword,
  navigate,
) => {
  e.preventDefault();
  if (password.value === confirmPassword.value) {
    api
      .post("registration/", {
        email: email.value,
        username: username.value,
        password: password.value,
      })
      .then(() => {
        navigate("/login");
      })
      .catch((error) => {
        const details = error.response?.data;
        const message =
          details?.password?.[0] ||
          details?.email?.[0] ||
          details?.username?.[0] ||
          "Не удалось зарегистрироваться";
        alert(message);
      });
  } else alert("Введёные пароли не совпадают.");
};
