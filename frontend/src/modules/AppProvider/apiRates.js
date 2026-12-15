import api from "../../api";

export const getRates = (setRates) => {
  return api
    .get("rates/")
    .then((res) => {
      setRates(res.data);
      return res.data;
    })
    .catch((error) => {
      console.error(error);
      return null;
    });
};
