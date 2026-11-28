package dev.beatjapgun.armory.client;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.armory.WorkshopModule;
import dev.beatjapgun.armory.GunLoadout.Fitting;
import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.RenderingHints;
import java.awt.geom.AffineTransform;
import java.awt.geom.Path2D;
import java.awt.image.BufferedImage;
import java.awt.image.DataBufferInt;
import java.util.ArrayList;
import java.util.EnumMap;
import javax.imageio.ImageIO;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Scanner;
import javax.xml.parsers.DocumentBuilderFactory;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.navigation.ScreenRectangle;
import net.minecraft.server.packs.resources.ResourceManager;
import org.joml.Matrix3x2f;
import org.w3c.dom.Element;

final class WorkshopDrawing {
    private static Map<WeaponBody, WorkshopDrawing> drawings = Map.of();
    private final List<Stroke> strokes = new ArrayList<>();
    private final EnumMap<WorkshopModule, Decal> decals = new EnumMap<>(WorkshopModule.class);
    private Layout lastLayout;
    private List<Span> rows = List.of();
    private final float minX, minY, width, height;

    private record Stroke(Color color, float weight, Path2D.Float path) {}
    private record Decal(float x, float y, float width, float height, BufferedImage image) {}
    record Point(int x, int y) {}
    private record Layout(int width, int height, List<Fitting> fittings) {}
    record Span(int x, int y, int endX, int color) {}

    static void reload(ResourceManager resources) {
        var loaded = new EnumMap<WeaponBody, WorkshopDrawing>(WeaponBody.class);
        try {
            var factory = DocumentBuilderFactory.newDefaultInstance();
            factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
            var xml = factory.newDocumentBuilder();
            var images = new EnumMap<WorkshopModule, BufferedImage>(WorkshopModule.class);
            for (var part : WorkshopModule.values()) {
                var id = Armory.id("textures/gui/fittings/" + part.getSerializedName() + ".png");
                try (var input = resources.open(id)) {
                    images.put(part, java.util.Objects.requireNonNull(ImageIO.read(input)));
                } catch (Exception e) {
                    throw new IllegalArgumentException("Could not read " + id, e);
                }
            }
            for (var body : WeaponBody.values()) {
                var id = Armory.id("workshop/" + body.id() + ".svg");
                try (var input = resources.open(id)) {
                    loaded.put(body, new WorkshopDrawing(xml.parse(input).getDocumentElement(), images));
                } catch (Exception e) {
                    throw new IllegalArgumentException("Could not read " + id, e);
                }
            }
        } catch (javax.xml.parsers.ParserConfigurationException e) {
            throw new IllegalStateException(e);
        }
        drawings = Map.copyOf(loaded);
    }

    private WorkshopDrawing(Element root, Map<WorkshopModule, BufferedImage> images) {
        var box = root.getAttribute("viewBox").trim().split("[,\\s]+");
        minX = Float.parseFloat(box[0]);
        minY = Float.parseFloat(box[1]);
        width = Float.parseFloat(box[2]);
        height = Float.parseFloat(box[3]);
        float defaultWeight = Float.parseFloat(root.getAttribute("stroke-width"));
        var paths = root.getElementsByTagName("path");
        for (int i = 0; i < paths.getLength(); i++) {
            var element = (Element)paths.item(i);
            int rgb = Integer.parseInt(element.getAttribute("stroke").substring(1), 16);
            float opacity = element.hasAttribute("opacity") ? Float.parseFloat(element.getAttribute("opacity")) : 1;
            var color = new Color(Math.round(255 * opacity) << 24 | rgb, true);
            float weight = element.hasAttribute("stroke-width") ? Float.parseFloat(element.getAttribute("stroke-width")) : defaultWeight;
            strokes.add(new Stroke(color, weight, path(element.getAttribute("d"))));
        }
        var placements = root.getElementsByTagName("image");
        for (int i = 0; i < placements.getLength(); i++) {
            var e = (Element)placements.item(i);
            var part = WorkshopModule.valueOf(e.getAttribute("id").toUpperCase(Locale.ROOT));
            decals.put(part, new Decal(number(e,"x"), number(e,"y"), number(e,"width"), number(e,"height"), images.get(part)));
        }
        if (decals.size() != images.size()) throw new IllegalArgumentException("Missing fitting placement");
    }

    private static float number(Element e, String attr) { return Float.parseFloat(e.getAttribute(attr)); }

    private Point origin(Decal d, int w, int h) {
        float scale = Math.min(w/width, h/height);
        return new Point(Math.round((w-width*scale)/2 + (d.x-minX)*scale),
                Math.round((h-height*scale)/2 + (d.y-minY)*scale));
    }

    static Point anchor(WeaponBody body, WorkshopModule part, int w, int h) {
        var drawing = drawings.get(body);
        var decal = drawing.decals.get(part);
        var p = drawing.origin(decal, w, h);
        float scale = Math.min(w/drawing.width, h/drawing.height);
        return new Point(p.x + Math.round(decal.width*scale/2), p.y + Math.round(decal.height*scale/2));
    }

    // The four editable SVGs use absolute moves, lines and Bézier curves.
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

    // Resolve paths on the same logical pixel grid as an inventory slot. Display scaling happens afterwards.
    private List<Span> pixelRows(Layout layout) {
        var image = new BufferedImage(layout.width, layout.height, BufferedImage.TYPE_INT_ARGB);
        var graphics = image.createGraphics();
        try {
            graphics.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_OFF);
            graphics.setRenderingHint(RenderingHints.KEY_STROKE_CONTROL, RenderingHints.VALUE_STROKE_NORMALIZE);
            float scale = Math.min(layout.width/width, layout.height/height);
            var fit = AffineTransform.getTranslateInstance((layout.width-width*scale)/2, (layout.height-height*scale)/2);
            fit.scale(scale, scale);
            fit.translate(-minX, -minY);
            for (var stroke : strokes) {
                graphics.setColor(stroke.color);
                graphics.setStroke(new BasicStroke(Math.max(1, Math.round(stroke.weight*scale)), BasicStroke.CAP_BUTT, BasicStroke.JOIN_MITER));
                graphics.draw(fit.createTransformedShape(stroke.path));
            }
            graphics.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_NEAREST_NEIGHBOR);
            var copies = new EnumMap<WorkshopModule, Integer>(WorkshopModule.class);
            for (var fitting : layout.fittings) {
                var d = decals.get(fitting.part());
                int copy = copies.merge(fitting.part(), 1, Integer::sum) - 1;
                var p = origin(d, layout.width, layout.height);
                int w = Math.round(d.width*scale), h = Math.round(d.height*scale);
                int x = Math.min(layout.width-w, p.x + 3*copy), y = Math.min(layout.height-h, p.y + 2*copy);
                graphics.drawImage(d.image, x, y, w, h, null);
            }
        } finally {
            graphics.dispose();
        }
        var pixels = ((DataBufferInt)image.getRaster().getDataBuffer()).getData();
        var rows = new ArrayList<Span>();
        for (int y=0; y<layout.height; y++) {
            int begin = 0;
            while (begin < layout.width) {
                int color = pixels[y*layout.width + begin];
                int end = begin + 1;
                while (end < layout.width && pixels[y*layout.width + end] == color) end++;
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
        var clip = g.peekScissorStack();
        var bounds = new ScreenRectangle(x,y,w,h).transformMaxBounds(g.pose());
        if (clip != null) bounds = bounds.intersection(clip);
        if (bounds != null) g.submitGuiElementRenderState(new WorkshopLinework(drawing.rows, new Matrix3x2f(g.pose()).translate(x,y), clip, bounds));
    }
}
