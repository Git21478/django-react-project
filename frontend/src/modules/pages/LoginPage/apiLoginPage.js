import api from "../../../api";
import { getUser } from "../../AppProvider/apiAppProvider";

export const login = (e, email, password, setUser, setIsAuthenticated) => {
  e.preventDefault();
  return api
    .post("login/", { email, password })
    .then(() => getUser(setUser, setIsAuthenticated));
};
