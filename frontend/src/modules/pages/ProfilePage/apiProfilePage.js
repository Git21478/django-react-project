import api from "../../../api";

// Profile
export const getProfile = (setProfile) => {
  return api
    .get("profile/me/")
    .then((res) => setProfile(res.data))
    .catch((err) => console.error(err));
};

export const updateUser = (email, username, setUser) => {
  return api
    .patch("user/me/", { email, username })
    .then((res) => {
      setUser(res.data);
      return res.data;
    });
};

export const updateProfile = (phone, city, avatarFile, setProfile) => {
  const profileData = new FormData();
  profileData.append("phone", phone ?? "");
  profileData.append("city", city ?? "");
  if (avatarFile instanceof File) {
    profileData.append("avatar", avatarFile);
  }

  return api
    .patch("profile/me/", profileData)
    .then((res) => {
      setProfile(res.data);
      return res.data;
    });
};
