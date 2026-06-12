const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

function asArray(value) {
  return Array.isArray(value) ? value : [];
}

function addWrappedText(slide, text, options) {
  slide.addText(String(text || ""), {
    fit: "shrink",
    fontFace: "Arial",
    breakLine: false,
    ...options,
  });
}

async function main() {
  const manifestPath = process.argv[2];
  if (!manifestPath) {
    throw new Error("Usage: node build_slides.js <slide_manifest.json>");
  }

  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
  const outputPath = path.resolve(path.dirname(manifestPath), manifest.output_path);
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });

  const pptx = new pptxgen();
  pptx.layout = "LAYOUT_WIDE";
  pptx.author = "YoutubeDriveStudyAgent";
  pptx.subject = manifest.source && manifest.source.url ? manifest.source.url : "";
  pptx.title = manifest.title || "Study Slides";
  pptx.company = "Local";
  pptx.lang = "en-US";
  pptx.theme = {
    headFontFace: "Arial",
    bodyFontFace: "Arial",
    lang: "en-US",
  };

  const titleSlide = pptx.addSlide();
  titleSlide.background = { color: "FFFFFF" };
  addWrappedText(titleSlide, manifest.title || "Study Slides", {
    x: 0.6,
    y: 1.8,
    w: 12,
    h: 1,
    fontSize: 30,
    bold: true,
    color: "111827",
  });
  if (manifest.source && manifest.source.url) {
    addWrappedText(titleSlide, manifest.source.url, {
      x: 0.6,
      y: 3.0,
      w: 12,
      h: 0.4,
      fontSize: 12,
      color: "4B5563",
    });
  }
  titleSlide.addNotes(`Source: ${(manifest.source && manifest.source.url) || ""}`);

  for (const item of asArray(manifest.slides)) {
    const slide = pptx.addSlide();
    slide.background = { color: "FFFFFF" };
    addWrappedText(slide, item.title || "Untitled", {
      x: 0.45,
      y: 0.25,
      w: 12.4,
      h: 0.45,
      fontSize: 22,
      bold: true,
      color: "111827",
    });
    addWrappedText(slide, item.time_range || "", {
      x: 0.45,
      y: 0.75,
      w: 4,
      h: 0.28,
      fontSize: 10,
      color: "6B7280",
    });

    if (item.image_path && fs.existsSync(item.image_path)) {
      slide.addImage({ path: item.image_path, x: 0.45, y: 1.15, w: 5.6, h: 3.15 });
    } else {
      slide.addShape(pptx.ShapeType.rect, {
        x: 0.45,
        y: 1.15,
        w: 5.6,
        h: 3.15,
        fill: { color: "F3F4F6" },
        line: { color: "D1D5DB" },
      });
      addWrappedText(slide, "No capture available", {
        x: 2.0,
        y: 2.55,
        w: 2.8,
        h: 0.3,
        fontSize: 12,
        color: "6B7280",
      });
    }

    addWrappedText(slide, item.summary || "", {
      x: 6.35,
      y: 1.15,
      w: 6.4,
      h: 1.1,
      fontSize: 14,
      color: "111827",
    });

    const bullets = asArray(item.key_points).slice(0, 4).map((point) => ({
      text: String(point),
      options: { bullet: { type: "bullet" } },
    }));
    slide.addText(bullets.length ? bullets : [{ text: "Review the transcript excerpt.", options: { bullet: { type: "bullet" } } }], {
      x: 6.35,
      y: 2.55,
      w: 6.4,
      h: 2.7,
      fontSize: 12,
      color: "374151",
      breakLine: false,
      fit: "shrink",
    });

    slide.addNotes(item.notes || item.summary || "");
  }

  await pptx.writeFile({ fileName: outputPath });
}

main().catch((error) => {
  console.error(error && error.stack ? error.stack : String(error));
  process.exit(1);
});
