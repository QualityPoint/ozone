"""Generate the website's brand assets from Ozone's files in ~/Projects/External-Projects/Ozone.

Sources (outside the repo):
  New-Branding/*.pdf   the brand identity guide: its page of logo forms is vector (GUIDE_LOGOS),
                       and its truck page holds the landing page's photo (GUIDE_PHOTO)
  New-Branding/logo.png   the mark alone, in colour on transparent
  References/ملف تشغيل أوزون نهائي copy.pdf
             the operation file: its pages are images of the support vehicles and safety gear in
             Ozone's former livery, rendered with poppler's pdftoppm and cropped (PHOTOS below)

The script writes:

  src/assets/brand/logo-color.svg     the horizontal logo, for light backgrounds
  src/assets/brand/logo-white.svg     the same in white, for dark backgrounds
  src/assets/brand/mark-color.svg, mark-white.svg   the mark alone, faded in section corners
  ../ozone/public/icons/logo.svg      the desk's apps screen tile: the white mark on red
  public/favicon.ico                  16/32/48 px: the mark
  public/favicon-32.png               browser tab
  public/apple-touch-icon.png         180 px, on white
  public/icon-192.png, icon-512.png   web app manifest icons, on white
  public/og-image.png                 1200x630 social preview: the logo above the red-to-grey bar
  src/assets/images/hero-photo.webp   the landing page's truck photo
  src/assets/images/equipment/<slug>.webp   the capabilities page's vehicle and gear photos
  src/assets/images/<folder>/<slug>.webp  photos embedded in the operation file (EMBEDDED_PHOTOS)
  src/assets/naqel/quality-point.webp      Naqel's developer's logo, for the Naqel page (QP_LOGO)

The Naqel page's developer logo comes from Quality Point's own media (QP_LOGO, outside the repo).

Usage (from frontend/):  ~/frappe-bench/env/bin/python scripts/build-brand-assets.py [SOURCE_DIR]
Requires Pillow (in the bench's env), and poppler-utils (pdftoppm and
pdfimages) for the photos.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image, ImageChops, ImageColor

FRONTEND = Path(__file__).resolve().parent.parent
SOURCE = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "Projects/External-Projects/Ozone")
BRANDING = SOURCE / "New-Branding"
BRAND_OUT = FRONTEND / "src/assets/brand"
IMAGES_OUT = FRONTEND / "src/assets/images"
PHOTOS_OUT = IMAGES_OUT / "equipment"
PUBLIC_OUT = FRONTEND / "public"
DESK_TILE = FRONTEND.parent / "ozone/public/icons/logo.svg"

RED = "#b21823"
GREY = "#808080"
WHITE = (255, 255, 255, 255)

# The guide's page of logo forms, and each logo's box on it in PDF points (left, top, right,
# bottom). Its red and grey paths inside the box are the logo; the fills are matched by their
# first digits, as pdftocairo writes them.
GUIDE_LOGOS = 3
LOGO_BOXES = {"logo": (310, 140, 560, 220), "mark": (125, 128, 232, 219)}
GUIDE_INKS = {"rgb(69.8": RED, "rgb(47.8": GREY}
SVG_NS = "http://www.w3.org/2000/svg"
# The truck photo on the guide's page of vehicles (`pdfimages -list`): (page, image number).
GUIDE_PHOTO = (21, 0)
GUIDE_PHOTO_WIDTH = 1280

# The operation file, and each photo's page and crop box at PHOTO_DPI (left, top, right, bottom),
# around the product only: below the page's header and its red section tag.
OPERATION_FILE = "References/ملف تشغيل أوزون نهائي copy.pdf"
PHOTO_DPI = 150
PHOTO_WIDTH = 1100
PHOTOS = {
	# The capabilities page: support vehicles and the crews' safety gear.
	"supervision-cars": (22, (100, 490, 1530, 1000)),
	"support-pickups": (23, (110, 380, 1670, 870)),
	"mobile-workshop": (25, (180, 450, 1460, 1010)),
	"staff-bus": (26, (310, 405, 1435, 1055)),
	"safety-gear": (37, (220, 280, 1545, 1110)),
}

# Photos embedded in the operation file, at their full resolution: published path under
# src/assets/images/ → (page, image number from `pdfimages -list`, trim the white page around it).
EMBEDDED_PHOTOS = {
	# The capabilities page's opening and methodology: the head office (pages 13 and 14).
	"office/towers": (13, 10, False),
	"office/entrance": (13, 8, False),
	"office/reception": (14, 5, False),
	# Its daily routes: the compactor truck of each sorting stream (pages 54 to 56).
	"equipment/route-residuals": (54, 0, True),
	"equipment/route-organics": (55, 0, True),
	"equipment/route-recyclables": (56, 0, True),
}
EMBEDDED_WIDTH = 1100

# Quality Point's logo (blue on white), trimmed to its ink, for the Naqel page's closing panel.
QP_LOGO = Path.home() / "Documents/Companies-Media/QP/QP_Software/assests/QualityPoint_Logo_Software.png"
QP_LOGO_WIDTH = 360


def guide() -> Path:
	"""The brand identity guide (the one PDF among the new branding's files)."""
	return next(BRANDING.glob("*.pdf"))


def guide_paths() -> list[tuple[tuple[float, float, float, float], str, str, str]]:
	"""Each red or grey path on the guide's page of logo forms: (box, ink, d, transform)."""
	with tempfile.TemporaryDirectory() as tmp:
		page = str(GUIDE_LOGOS)
		subprocess.run(
			["pdftocairo", "-svg", "-f", page, "-l", page, str(guide()), f"{tmp}/page.svg"], check=True
		)
		root = ElementTree.parse(f"{tmp}/page.svg").getroot()
	paths = []
	for element in root.iter(f"{{{SVG_NS}}}path"):
		fill, d, transform = element.get("fill", ""), element.get("d", ""), element.get("transform", "")
		ink = next((ink for start, ink in GUIDE_INKS.items() if fill.startswith(start)), None)
		if not ink:
			continue
		a, b, c, e, x0, y0 = map(float, transform[7:-1].split(",")) if transform else (1, 0, 0, 1, 0, 0)
		numbers = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", d)]
		points = [
			(a * x + c * y + x0, b * x + e * y + y0) for x, y in zip(numbers[::2], numbers[1::2], strict=True)
		]
		xs, ys = [x for x, _ in points], [y for _, y in points]
		paths.append(((min(xs), min(ys), max(xs), max(ys)), ink, d, transform))
	return paths


def vector_logo(paths: list, area: str) -> tuple[list, tuple[float, float, float, float]]:
	"""The paths inside LOGO_BOXES[area], and the box around them."""
	left, top, right, bottom = LOGO_BOXES[area]
	inside = [
		p for p in paths if p[0][0] >= left and p[0][1] >= top and p[0][2] <= right and p[0][3] <= bottom
	]
	if not inside:
		raise SystemExit(f"no logo found at {LOGO_BOXES[area]} on page {GUIDE_LOGOS} of the guide")
	boxes = [p[0] for p in inside]
	return inside, (
		min(b[0] for b in boxes),
		min(b[1] for b in boxes),
		max(b[2] for b in boxes),
		max(b[3] for b in boxes),
	)


def write_svg(name: str, paths: list, box: tuple, ink: str | None = None) -> None:
	"""An SVG of `paths` trimmed to `box`, in their own inks or all in `ink`."""
	left, top, right, bottom = box
	view = f"{left - 0.5:.2f} {top - 0.5:.2f} {right - left + 1:.2f} {bottom - top + 1:.2f}"
	body = "".join(
		f'<path fill="{ink or own}" d="{d}"' + (f' transform="{transform}"' if transform else "") + "/>"
		for _, own, d, transform in paths
	)
	svg = f'<svg xmlns="{SVG_NS}" viewBox="{view}">{body}</svg>\n'
	(BRAND_OUT / f"{name}.svg").write_text(svg, encoding="utf-8")


def write_logos() -> tuple[float, float, float, float]:
	"""The logo and the mark as SVG; returns the logo's box on the guide's page."""
	paths = guide_paths()
	logo, logo_box = vector_logo(paths, "logo")
	write_svg("logo-color", logo, logo_box)
	write_svg("logo-white", logo, logo_box, "#ffffff")
	mark, mark_box = vector_logo(paths, "mark")
	write_svg("mark-color", mark, mark_box)
	write_svg("mark-white", mark, mark_box, "#ffffff")
	write_desk_tile(mark, mark_box)
	return logo_box


def write_desk_tile(mark: list, box: tuple) -> None:
	"""The desk's apps screen tile: the white mark on a red square; the desk rounds its corners."""
	left, top, right, bottom = box
	view = f"{left:.2f} {top:.2f} {right - left:.2f} {bottom - top:.2f}"
	body = "".join(
		f'<path fill="#ffffff" d="{d}"' + (f' transform="{transform}"' if transform else "") + "/>"
		for _, _, d, transform in mark
	)
	DESK_TILE.write_text(
		f'<svg xmlns="{SVG_NS}" viewBox="0 0 54 54"><rect width="54" height="54" fill="{RED}"/>'
		f'<svg x="8" y="8" width="38" height="38" viewBox="{view}">{body}</svg></svg>\n',
		encoding="utf-8",
	)


def square(img: Image.Image, size: int, background=None, fill: float = 0.86) -> Image.Image:
	"""`img` centred on a square canvas, scaled to `fill` of its side."""
	canvas = Image.new("RGBA", (size, size), background or (0, 0, 0, 0))
	scale = fill * size / max(img.size)
	art = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
	canvas.alpha_composite(art, ((size - art.width) // 2, (size - art.height) // 2))
	return canvas


def rendered_logo(box: tuple, dpi: int = 400) -> Image.Image:
	"""The logo as pixels, on the guide's white: its box of the page, rendered by poppler."""
	left, top, right, bottom = (round(v * dpi / 72) for v in box)
	with tempfile.TemporaryDirectory() as tmp:
		page = str(GUIDE_LOGOS)
		crop = ["-x", str(left), "-y", str(top), "-W", str(right - left), "-H", str(bottom - top)]
		subprocess.run(
			[
				"pdftoppm",
				"-r",
				str(dpi),
				"-png",
				"-singlefile",
				"-f",
				page,
				"-l",
				page,
				*crop,
				str(guide()),
				f"{tmp}/logo",
			],
			check=True,
		)
		return Image.open(f"{tmp}/logo.png").convert("RGB")


def brand_bar(width: int, height: int) -> Image.Image:
	"""The identity's red-to-grey bar, as on an Arabic page: red on the right."""
	ends = Image.new("RGB", (2, 1))
	ends.putpixel((0, 0), ImageColor.getrgb(GREY))
	ends.putpixel((1, 0), ImageColor.getrgb(RED))
	return ends.resize((width, height), Image.BILINEAR)


def og_image(logo: Image.Image) -> Image.Image:
	width, height, bar = 1200, 630, 18
	image = Image.new("RGB", (width, height), WHITE[:3])
	art = scaled(logo, 720)
	image.paste(art, ((width - art.width) // 2, (height - art.height) // 2))
	image.paste(brand_bar(width, bar), (0, height - bar))
	return image


def write_photos() -> None:
	"""Each PHOTOS entry: its page rendered at PHOTO_DPI, cropped, scaled to PHOTO_WIDTH, as WebP.
	The photos keep the documents' off-white background; the site shows them on white cards."""
	PHOTOS_OUT.mkdir(parents=True, exist_ok=True)
	with tempfile.TemporaryDirectory() as tmp:
		for slug, (page, box) in PHOTOS.items():
			stem = Path(tmp) / slug
			subprocess.run(
				[
					"pdftoppm",
					"-r",
					str(PHOTO_DPI),
					"-png",
					"-singlefile",
					"-f",
					str(page),
					"-l",
					str(page),
					str(SOURCE / OPERATION_FILE),
					str(stem),
				],
				check=True,
			)
			photo = Image.open(f"{stem}.png").convert("RGB").crop(box)
			photo = photo.resize(
				(PHOTO_WIDTH, round(photo.height * PHOTO_WIDTH / photo.width)), Image.LANCZOS
			)
			photo.save(PHOTOS_OUT / f"{slug}.webp", quality=82, method=6)


def embedded_image(page: int, number: int) -> Image.Image:
	"""An image embedded in the operation file, at its own resolution (`pdfimages -list`)."""
	with tempfile.TemporaryDirectory() as tmp:
		subprocess.run(
			["pdfimages", "-f", str(page), "-l", str(page), "-j", str(SOURCE / OPERATION_FILE), f"{tmp}/img"],
			check=True,
		)
		image = Image.open(f"{tmp}/img-{number:03d}.jpg")
		# Adobe CMYK JPEGs: Pillow reads their inks inverted.
		return (ImageChops.invert(image) if image.mode == "CMYK" else image).convert("RGB")


def scaled(image: Image.Image, width: int) -> Image.Image:
	"""`image` at most `width` wide."""
	if image.width <= width:
		return image
	return image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)


def trimmed(image: Image.Image, margin: float) -> Image.Image:
	"""`image` cropped to its subject on a white ground, keeping `margin` of its width around it."""
	ink = ImageChops.difference(image, Image.new("RGB", image.size, WHITE[:3])).convert("L")
	box = ink.point(lambda v: 255 if v > 24 else 0).getbbox()
	pad = round(image.width * margin)
	return image.crop(
		(
			max(box[0] - pad, 0),
			max(box[1] - pad, 0),
			min(box[2] + pad, image.width),
			min(box[3] + pad, image.height),
		)
	)


def write_embedded_photos() -> None:
	"""Each EMBEDDED_PHOTOS entry as WebP, trimmed to its subject on the white page when asked."""
	for path, (page, number, trim) in EMBEDDED_PHOTOS.items():
		photo = embedded_image(page, number)
		if trim:
			photo = trimmed(photo, 0.02)
		out = IMAGES_OUT / f"{path}.webp"
		out.parent.mkdir(parents=True, exist_ok=True)
		scaled(photo, EMBEDDED_WIDTH).save(out, quality=82, method=6)


def write_hero_photo() -> None:
	"""The landing page's truck photo, from the guide."""
	page, number = GUIDE_PHOTO
	with tempfile.TemporaryDirectory() as tmp:
		subprocess.run(
			["pdfimages", "-f", str(page), "-l", str(page), "-png", str(guide()), f"{tmp}/img"], check=True
		)
		photo = Image.open(f"{tmp}/img-{number:03d}.png").convert("RGB")
	scaled(photo, GUIDE_PHOTO_WIDTH).save(IMAGES_OUT / "hero-photo.webp", quality=84, method=6)


def write_qp_logo() -> None:
	"""Quality Point's logo on its white ground (the page shows it on a white plate), trimmed."""
	logo = trimmed(Image.open(QP_LOGO).convert("RGB"), 0)
	out = FRONTEND / "src/assets/naqel/quality-point.webp"
	scaled(logo, QP_LOGO_WIDTH).save(out, lossless=True, method=6)


def main() -> None:
	BRAND_OUT.mkdir(parents=True, exist_ok=True)
	PUBLIC_OUT.mkdir(parents=True, exist_ok=True)
	logo_box = write_logos()

	mark = Image.open(BRANDING / "logo.png").convert("RGBA")
	mark = mark.crop(mark.getchannel("A").getbbox())
	square(mark, 32, fill=0.98).save(PUBLIC_OUT / "favicon-32.png", optimize=True)
	icons = [square(mark, size, fill=0.98) for size in (16, 32, 48)]
	icons[-1].save(PUBLIC_OUT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)], append_images=icons[:-1])
	square(mark, 180, WHITE, fill=0.76).save(PUBLIC_OUT / "apple-touch-icon.png", optimize=True)
	for size in (192, 512):
		square(mark, size, WHITE, fill=0.76).save(PUBLIC_OUT / f"icon-{size}.png", optimize=True)
	og_image(rendered_logo(logo_box)).save(PUBLIC_OUT / "og-image.png", optimize=True)
	write_hero_photo()
	write_photos()
	write_embedded_photos()
	write_qp_logo()
	print(f"wrote brand assets from {SOURCE}")


if __name__ == "__main__":
	main()
