document.documentElement.classList.add("js");

const revealItems = document.querySelectorAll("[data-reveal]");

if ("IntersectionObserver" in window) {
  const revealObserver = new IntersectionObserver(
    (entries, observer) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      }
    },
    { threshold: 0.12 },
  );
  revealItems.forEach((item) => revealObserver.observe(item));
} else {
  revealItems.forEach((item) => item.classList.add("is-visible"));
}

const releaseVersion = document.querySelector("#release-version");

async function updateDownloadLinks() {
  const downloads = [
    {
      id: "download-windows",
      statusId: "windows-status",
      asset: "FACTUR.exe",
      platform: "Windows",
    },
    {
      id: "download-mac-arm64",
      statusId: "mac-arm64-status",
      asset: "FACTUR-mac-arm64.dmg",
      unsignedAsset: "FACTUR-mac-arm64-unsigned.dmg",
      platform: "Mac · Apple Silicon",
    },
    {
      id: "download-mac-x86",
      statusId: "mac-x86-status",
      asset: "FACTUR-mac-x86_64.dmg",
      unsignedAsset: "FACTUR-mac-x86_64-unsigned.dmg",
      platform: "Mac · Intel",
    },
  ];

  try {
    const response = await fetch(
      "https://api.github.com/repos/OwenFasal/FACTUR/releases/latest",
      { headers: { Accept: "application/vnd.github+json" } },
    );
    if (!response.ok) {
      throw new Error(`GitHub returned ${response.status}`);
    }

    const release = await response.json();
    const versionLabel = release.tag_name || "versión estable";
    let availableDownloads = 0;
    const pendingPlatforms = [];
    let hasUnsignedMacDownloads = false;

    for (const download of downloads) {
      const link = document.getElementById(download.id);
      const status = document.getElementById(download.statusId);
      const signedAsset = release.assets.find((item) => item.name === download.asset);
      const unsignedAsset = download.unsignedAsset
        ? release.assets.find((item) => item.name === download.unsignedAsset)
        : null;
      const asset = signedAsset || unsignedAsset;
      const isUnsignedMac = !signedAsset && Boolean(unsignedAsset);
      if (asset) {
        link.href = asset.browser_download_url;
        link.removeAttribute("aria-disabled");
        link.removeAttribute("tabindex");
        link.setAttribute(
          "aria-label",
          `Descargar ${asset.name} de FACTUR ${versionLabel}${isUnsignedMac ? ", DMG experimental sin firma de Apple" : ""}`,
        );
        status.textContent = isUnsignedMac
          ? `Descargar ${versionLabel} · experimental, sin firma Apple`
          : `Descargar ${versionLabel}`;
        hasUnsignedMacDownloads ||= isUnsignedMac;
        availableDownloads += 1;
      } else {
        link.href = "#descargas";
        link.setAttribute("aria-disabled", "true");
        link.setAttribute("tabindex", "-1");
        status.textContent = `${download.platform} pendiente de publicación · ${versionLabel}`;
        pendingPlatforms.push(download.platform);
      }
    }
    document.getElementById("mac-gatekeeper-warning").hidden = !hasUnsignedMacDownloads;
    if (availableDownloads === downloads.length) {
      releaseVersion.textContent = `Última versión: ${versionLabel} · Descargas directas de GitHub`;
    } else if (availableDownloads > 0) {
      releaseVersion.textContent = `FACTUR ${versionLabel}: ${availableDownloads} de ${downloads.length} descargas disponibles. Pendientes: ${pendingPlatforms.join(", ")}.`;
    } else {
      releaseVersion.textContent = `La descarga directa de FACTUR 1.4 aún no está disponible (última publicación: ${versionLabel}).`;
    }
  } catch (error) {
    console.warn("No se pudieron consultar los paquetes de FACTUR:", error);
    document.getElementById("mac-gatekeeper-warning").hidden = true;
    releaseVersion.textContent = "No se pudieron comprobar las descargas de FACTUR.";
    for (const download of downloads) {
      const link = document.getElementById(download.id);
      const status = document.getElementById(download.statusId);
      link.href = "#descargas";
      link.setAttribute("aria-disabled", "true");
      link.setAttribute("tabindex", "-1");
      status.textContent = "No se pudo comprobar el paquete.";
    }
  }
}

updateDownloadLinks();
