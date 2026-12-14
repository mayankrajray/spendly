// landing.js — "See how it works" video modal.
//
// Uses the native <dialog> element: showModal() gives us the overlay,
// focus trapping and Esc-to-close for free, with no library.
//
// The video is stopped by removing the iframe's src on close rather than
// pausing it through the YouTube player API. Unloading the player is the
// only approach that is guaranteed to stop audio, needs no extra script,
// and also means YouTube is never contacted until the user opens the modal.

(function () {
    const modal = document.getElementById("video-modal");
    const openButton = document.querySelector("[data-open-video]");
    if (!modal || !openButton) return;

    const closeButton = modal.querySelector("[data-close-video]");
    const iframe = modal.querySelector("iframe");

    openButton.addEventListener("click", function () {
        iframe.src = modal.dataset.videoSrc;
        modal.showModal();
    });

    closeButton.addEventListener("click", function () {
        modal.close();
    });

    // The dialog box itself has no padding, so a click whose target is the
    // <dialog> element can only have landed on its backdrop, i.e. outside.
    modal.addEventListener("click", function (event) {
        if (event.target === modal) modal.close();
    });

    // "close" fires for every way the dialog can close (button, backdrop,
    // Esc key), so the video is stopped in exactly one place.
    modal.addEventListener("close", function () {
        iframe.removeAttribute("src");
    });
})();
