package dev.beatjapgun.armory.client;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunLoadout.Fitting;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.armory.WorkshopModule;
import java.awt.AlphaComposite;
import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.Rectangle;
import java.awt.RenderingHints;
import java.awt.geom.AffineTransform;
import java.awt.geom.Path2D;
import java.awt.image.BufferedImage;
import java.awt.image.DataBufferInt;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Scanner;
import java.util.function.Consumer;
import javax.xml.parsers.DocumentBuilder;
import javax.xml.parsers.DocumentBuilderFactory;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.navigation.ScreenRectangle;
import net.minecraft.server.packs.resources.ResourceManager;
import org.joml.Matrix3x2f;
import org.w3c.dom.Element;

final class WorkshopDrawing {
    private static Map<WeaponBody, WorkshopDrawing> drawings = Map.of();
    private static Map<WorkshopModule, List<Span>> slotIcons = Map.of();
    private final LineArt bodyArt;
    private final EnumMap<WorkshopModule, Decal> decals = new EnumMap<>(WorkshopModule.class);
    private Layout lastLayout;
    private List<Span> rows = List.of();

    private record Stroke(Color color, float weight, Path2D.Float path, boolean knockout) {}
    private record Decal(float x, float y, float width, float height, LineArt art) {}
    private record Layout(int width, int height, List<Fitting> fittings) {}
    record Point(int x, int y) {}
    record Span(int x, int y, int endX, int color) {}

    static void reload(ResourceManager resources) {
        var loaded = new EnumMap<WeaponBody, WorkshopDrawing>(WeaponBody.class);
        var parts = new EnumMap<WorkshopModule, LineArt>(WorkshopModule.class);
        var icons = new EnumMap<WorkshopModule, List<Span>>(WorkshopModule.class);
        try {
            var factory = DocumentBuilderFactory.newDefaultInstance();
            factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
            var xml = factory.newDocumentBuilder();
            for (var part : WorkshopModule.values()) {
                var art = new LineArt(readSvg(resources, xml, "fittings/" + part.getSerializedName()));
                parts.put(part, art);
                icons.put(part, rasterize(16, 16, g -> art.paint(g, 0, 0, 16, 16)));
            }
            for (var body : WeaponBody.values()) {
                loaded.put(body, new WorkshopDrawing(readSvg(resources, xml, body.id()), parts));
            }
        } catch (javax.xml.parsers.ParserConfigurationException e) {
            throw new IllegalStateException(e);
        }
        drawings = Map.copyOf(loaded);
        slotIcons = Map.copyOf(icons);
    }

    private static Element readSvg(ResourceManager resources, DocumentBuilder xml, String name) {
        var id = Armory.id("workshop/" + name + ".svg");
        try (var input = resources.open(id)) {
            return xml.parse(input).getDocumentElement();
        } catch (Exception e) {
            throw new IllegalArgumentException("Could not read " + id, e);
        }
    }

    private WorkshopDrawing(Element root, Map<WorkshopModule, LineArt> parts) {
        bodyArt = new LineArt(root);
        var placements = root.getElementsByTagName("image");
        for (int i = 0; i < placements.getLength(); i++) {
            var e = (Element)placements.item(i);
            var part = WorkshopModule.valueOf(e.getAttribute("id").toUpperCase(Locale.ROOT));
            decals.put(part, new Decal(number(e,"x"), number(e,"y"), number(e,"width"), number(e,"height"), parts.get(part)));
        }
        // The original drawings only mark five positions. Anchor the others to each body's existing artwork.
        var front = decals.get(WorkshopModule.CALIBRATION_SCREW);
        var rear = decals.get(WorkshopModule.BUDDY_PORTRAIT);
        float bladeX = Math.min(front.x + 24, bodyArt.width - 104);
        decals.putIfAbsent(WorkshopModule.BAYONET, new Decal(bladeX, front.y + 19, 103.33F, 26.67F, parts.get(WorkshopModule.BAYONET)));
        decals.putIfAbsent(WorkshopModule.BIPOD, new Decal(bladeX - 68, front.y + 21, 63.33F, 50, parts.get(WorkshopModule.BIPOD)));
        decals.putIfAbsent(WorkshopModule.SLING, new Decal(rear.x + rear.width + 6, rear.y - 8, 73.33F, 40, parts.get(WorkshopModule.SLING)));
        if (decals.size() != parts.size()) throw new IllegalArgumentException("Missing fitting placement");
    }

    private static float number(Element e, String attr) { return Float.parseFloat(e.getAttribute(attr)); }

    private static final class LineArt {
        final float minX, minY, width, height;
        final List<Stroke> strokes = new ArrayList<>();

        LineArt(Element root) {
            var box = root.getAttribute("viewBox").trim().split("[,\\s]+");
            minX = Float.parseFloat(box[0]);
            minY = Float.parseFloat(box[1]);
            width = Float.parseFloat(box[2]);
            height = Float.parseFloat(box[3]);
            float defaultWeight = number(root, "stroke-width");
            var paths = root.getElementsByTagName("path");
            for (int i = 0; i < paths.getLength(); i++) {
                var e = (Element)paths.item(i);
                int rgb = Integer.parseInt(e.getAttribute("stroke").substring(1), 16);
                float opacity = e.hasAttribute("opacity") ? number(e,"opacity") : 1;
                var color = new Color(Math.round(255 * opacity) << 24 | rgb, true);
                float weight = e.hasAttribute("stroke-width") ? number(e,"stroke-width") : defaultWeight;
                strokes.add(new Stroke(color, weight, path(e.getAttribute("d")), Boolean.parseBoolean(e.getAttribute("data-knockout"))));
            }
        }

        float scale(int w, int h) { return Math.min(w/width, h/height); }

        void paint(Graphics2D g, int x, int y, int w, int h) {
            float scale = scale(w,h);
            var fit = AffineTransform.getTranslateInstance(x+(w-width*scale)/2, y+(h-height*scale)/2);
            fit.scale(scale, scale);
            fit.translate(-minX, -minY);
            for (var stroke : strokes) {
                var shape = fit.createTransformedShape(stroke.path);
                // Clear only the covered body lines. The workshop grid stays visible through the drawing.
                if (stroke.knockout) {
                    g.setComposite(AlphaComposite.Clear);
                    g.fill(shape);
                    g.setComposite(AlphaComposite.SrcOver);
                }
                g.setColor(stroke.color);
                g.setStroke(new BasicStroke(Math.max(1, Math.round(stroke.weight*scale)), BasicStroke.CAP_BUTT, BasicStroke.JOIN_MITER));
                g.draw(shape);
            }
        }
    }

    private Rectangle decalBounds(Decal d, int w, int h, int copy) {
        float s = bodyArt.scale(w, h);
        int width = Math.round(d.width*s), height = Math.round(d.height*s);
        int x = Math.round((w-bodyArt.width*s)/2 + (d.x-bodyArt.minX)*s);
        int y = Math.round((h-bodyArt.height*s)/2 + (d.y-bodyArt.minY)*s);
        return new Rectangle(Math.min(w-width, x+3*copy), Math.min(h-height, y+2*copy), width, height);
    }

    static Point anchor(WeaponBody body, WorkshopModule part, int w, int h) {
        var drawing = drawings.get(body);
        var bounds = drawing.decalBounds(drawing.decals.get(part), w, h, 0);
        return new Point(bounds.x+bounds.width/2, bounds.y+bounds.height/2);
    }

    private static Path2D.Float path(String data) {
        var path = new Path2D.Float();
        try (var tokens = new Scanner(data.replaceAll("([MLHVQCAZmlhvz])", " $1 ")).useDelimiter("[,\\s]+").useLocale(Locale.ROOT)) {
            while (tokens.hasNext()) {
                var at = path.getCurrentPoint();
                double x = at == null ? 0 : at.getX(), y = at == null ? 0 : at.getY();
                switch (tokens.next()) {
                    case "M" -> path.moveTo(tokens.nextFloat(), tokens.nextFloat());
                    case "m" -> path.moveTo(x + tokens.nextFloat(), y + tokens.nextFloat());
                    case "l" -> path.lineTo(x + tokens.nextFloat(), y + tokens.nextFloat());
                    case "h" -> path.lineTo(x + tokens.nextFloat(), y);
                    case "v" -> path.lineTo(x, y + tokens.nextFloat());
                    case "z" -> path.closePath();
                    case "L" -> path.lineTo(tokens.nextFloat(), tokens.nextFloat());
                    case "A" -> arc(path, tokens.nextFloat(), tokens.nextFloat(), tokens.nextFloat(),
                            tokens.nextFloat() != 0, tokens.nextFloat() != 0, tokens.nextFloat(), tokens.nextFloat());
                    case "H" -> path.lineTo(tokens.nextFloat(), path.getCurrentPoint().getY());
                    case "V" -> path.lineTo(path.getCurrentPoint().getX(), tokens.nextFloat());
                    case "Q" -> path.quadTo(tokens.nextFloat(), tokens.nextFloat(), tokens.nextFloat(), tokens.nextFloat());
                    case "C" -> path.curveTo(tokens.nextFloat(), tokens.nextFloat(), tokens.nextFloat(), tokens.nextFloat(), tokens.nextFloat(), tokens.nextFloat());
                    case "Z" -> path.closePath();
                    default -> throw new IllegalArgumentException("Unsupported SVG path " + data);
                }
            }
        }
        return path;
    }

    // SVG elliptical arc: endpoint-to-center conversion from the SVG spec, drawn as short line segments.
    private static void arc(Path2D.Float path, double rx, double ry, double degrees, boolean large, boolean sweep,
                            double x2, double y2) {
        var from = path.getCurrentPoint();
        double x1 = from.getX(), y1 = from.getY();
        rx = Math.abs(rx);
        ry = Math.abs(ry);
        if (x1 == x2 && y1 == y2) return;
        if (rx == 0 || ry == 0) { path.lineTo(x2, y2); return; }
        double phi = Math.toRadians(degrees), cos = Math.cos(phi), sin = Math.sin(phi);
        double dx = (x1 - x2) / 2, dy = (y1 - y2) / 2;
        double xp = cos * dx + sin * dy, yp = -sin * dx + cos * dy;
        double lambda = xp * xp / (rx * rx) + yp * yp / (ry * ry);
        if (lambda > 1) { rx *= Math.sqrt(lambda); ry *= Math.sqrt(lambda); }
        double num = rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp;
        double coef = (large == sweep ? -1 : 1) * Math.sqrt(Math.max(0, num / (rx * rx * yp * yp + ry * ry * xp * xp)));
        double cxp = coef * rx * yp / ry, cyp = -coef * ry * xp / rx;
        double cx = cos * cxp - sin * cyp + (x1 + x2) / 2, cy = sin * cxp + cos * cyp + (y1 + y2) / 2;
        double start = Math.atan2((yp - cyp) / ry, (xp - cxp) / rx);
        double turn = Math.atan2((-yp - cyp) / ry, (-xp - cxp) / rx) - start;
        if (sweep && turn < 0) turn += 2 * Math.PI;
        if (!sweep && turn > 0) turn -= 2 * Math.PI;
        int steps = Math.max(4, (int) Math.ceil(Math.abs(turn) / (Math.PI / 16)));
        for (int i = 1; i <= steps; i++) {
            double t = start + turn * i / steps, ex = rx * Math.cos(t), ey = ry * Math.sin(t);
            path.lineTo(cx + cos * ex - sin * ey, cy + sin * ex + cos * ey);
        }
    }

    private List<Span> pixelRows(Layout layout) {
        return rasterize(layout.width, layout.height, g -> {
            bodyArt.paint(g, 0, 0, layout.width, layout.height);
            var copies = new EnumMap<WorkshopModule, Integer>(WorkshopModule.class);
            for (var fitting : layout.fittings) {
                var d = decals.get(fitting.part());
                int copy = copies.merge(fitting.part(), 1, Integer::sum) - 1;
                var b = decalBounds(d, layout.width, layout.height, copy);
                d.art.paint(g, b.x, b.y, b.width, b.height);
            }
        });
    }

    private static List<Span> rasterize(int width, int height, Consumer<Graphics2D> painter) {
        var image = new BufferedImage(width, height, BufferedImage.TYPE_INT_ARGB);
        var g = image.createGraphics();
        try {
            g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_OFF);
            g.setRenderingHint(RenderingHints.KEY_STROKE_CONTROL, RenderingHints.VALUE_STROKE_NORMALIZE);
            painter.accept(g);
        } finally {
            g.dispose();
        }
        var pixels = ((DataBufferInt)image.getRaster().getDataBuffer()).getData();
        var rows = new ArrayList<Span>();
        for (int y=0; y<height; y++) {
            int begin = 0;
            while (begin < width) {
                int color = pixels[y*width + begin];
                int end = begin + 1;
                while (end < width && pixels[y*width + end] == color) end++;
                if ((color >>> 24) != 0) rows.add(new Span(begin, y, end, color));
                begin = end;
            }
        }
        return List.copyOf(rows);
    }

    static void draw(GuiGraphicsExtractor g, WeaponBody body, List<Fitting> fittings, int x, int y, int w, int h) {
        var drawing = drawings.get(body);
        var layout = new Layout(w, h, fittings);
        if (!layout.equals(drawing.lastLayout)) {
            drawing.rows = drawing.pixelRows(layout);
            drawing.lastLayout = layout;
        }
        drawRows(g, drawing.rows, x, y, w, h);
    }

    static void drawSlot(GuiGraphicsExtractor g, WorkshopModule part, int x, int y) {
        drawRows(g, slotIcons.get(part), x, y, 16, 16);
    }

    private static void drawRows(GuiGraphicsExtractor g, List<Span> rows, int x, int y, int w, int h) {
        var clip = g.peekScissorStack();
        var bounds = new ScreenRectangle(x,y,w,h).transformMaxBounds(g.pose());
        if (clip != null) bounds = bounds.intersection(clip);
        if (bounds != null) g.submitGuiElementRenderState(new WorkshopLinework(rows, new Matrix3x2f(g.pose()).translate(x,y), clip, bounds));
    }
}
