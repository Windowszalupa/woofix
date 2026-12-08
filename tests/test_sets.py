from woofix_installer.sets import BY_ID, SETS, resolve


def test_ids_are_unique():
    assert len(BY_ID) == len(SETS)


def test_games_bring_repos_and_32bit_mesa():
    repos, pkgs = resolve(["games"], gpu="amd")
    assert repos == ["void-repo-nonfree", "void-repo-multilib", "void-repo-multilib-nonfree"]
    assert "steam" in pkgs and "mesa-dri-32bit" in pkgs


def test_nvidia_games_skip_mesa_32bit():
    _, pkgs = resolve(["games"], gpu="nvidia")
    assert "mesa-dri-32bit" not in pkgs


def test_shared_packages_are_listed_once():
    _, pkgs = resolve(["media", "stream"])
    assert pkgs.count("easyeffects") == 1


def test_restricted_packages_are_not_offered():
    every = {p for s in SETS for p in s.packages}
    assert not every & {"discord", "msttcorefonts", "spotify"}


def test_nothing_chosen_means_nothing_to_install():
    assert resolve([]) == ([], [])
