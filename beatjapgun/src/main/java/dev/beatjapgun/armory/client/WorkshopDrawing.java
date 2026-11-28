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
        try (var tokens = new Scanner(data.replaceAll("([MLHVQCZ])", " $1 ")).useDelimiter("[,\\s]+").useLocale(Locale.ROOT)) {
            while (tokens.hasNext()) {
                switch (tokens.next()) {
                    case "M" -> path.moveTo(tokens.nextFloat(), tokens.nextFloat());
                    case "L" -> path.lineTo(tokens.nextFloat(), tokens.nextFloat());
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
