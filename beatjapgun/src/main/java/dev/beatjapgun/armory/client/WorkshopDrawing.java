package dev.beatjapgun.armory.client;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.WeaponBody;
import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.RenderingHints;
import java.awt.geom.AffineTransform;
import java.awt.geom.Path2D;
import java.awt.image.BufferedImage;
import java.awt.image.DataBufferInt;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.HashMap;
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
    private final Map<Layout, List<Span>> layouts = new HashMap<>();
    private final float minX, minY, width, height;

    private record Stroke(String layer, Color color, float weight, Path2D.Float path) {}
    private record Layout(int width, int height, boolean optic, boolean extension) {}
    record Span(int x, int y, int endX, int color) {}

    static void reload(ResourceManager resources) {
        var loaded = new EnumMap<WeaponBody, WorkshopDrawing>(WeaponBody.class);
        try {
            var factory = DocumentBuilderFactory.newDefaultInstance();
            factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
            var xml = factory.newDocumentBuilder();
            for (var body : WeaponBody.values()) {
                var id = Armory.id("workshop/" + body.id() + ".svg");
                try (var input = resources.open(id)) {
                    loaded.put(body, new WorkshopDrawing(xml.parse(input).getDocumentElement()));
                } catch (Exception e) {
                    throw new IllegalArgumentException("Could not read " + id, e);
                }
            }
        } catch (javax.xml.parsers.ParserConfigurationException e) {
            throw new IllegalStateException(e);
        }
        drawings = Map.copyOf(loaded);
    }

    private WorkshopDrawing(Element root) {
        var box = root.getAttribute("viewBox").trim().split("[,\\s]+");
        minX = Float.parseFloat(box[0]);
        minY = Float.parseFloat(box[1]);
        width = Float.parseFloat(box[2]);
        height = Float.parseFloat(box[3]);
        float defaultWeight = Float.parseFloat(root.getAttribute("stroke-width"));
        var paths = root.getElementsByTagName("path");
        for (int i = 0; i < paths.getLength(); i++) {
            var element = (Element)paths.item(i);
            var layer = (Element)element.getParentNode();
            int rgb = Integer.parseInt(element.getAttribute("stroke").substring(1), 16);
            float opacity = element.hasAttribute("opacity") ? Float.parseFloat(element.getAttribute("opacity")) : 1;
            var color = new Color(Math.round(255 * opacity) << 24 | rgb, true);
            float weight = element.hasAttribute("stroke-width") ? Float.parseFloat(element.getAttribute("stroke-width")) : defaultWeight;
            strokes.add(new Stroke(layer.getAttribute("id"), color, weight, path(element.getAttribute("d"))));
        }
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
                if (stroke.layer.equals("optic") && !layout.optic || stroke.layer.equals("extension") && !layout.extension) continue;
                graphics.setColor(stroke.color);
                graphics.setStroke(new BasicStroke(Math.max(1, Math.round(stroke.weight*scale)), BasicStroke.CAP_BUTT, BasicStroke.JOIN_MITER));
                graphics.draw(fit.createTransformedShape(stroke.path));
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

    static void draw(GuiGraphicsExtractor g, WeaponBody body, boolean optic, boolean extension, int x, int y, int w, int h) {
        var drawing = drawings.get(body);
        var rows = drawing.layouts.computeIfAbsent(new Layout(w,h,optic,extension), drawing::pixelRows);
        var clip = g.peekScissorStack();
        var bounds = new ScreenRectangle(x,y,w,h).transformMaxBounds(g.pose());
        if (clip != null) bounds = bounds.intersection(clip);
        if (bounds != null) g.submitGuiElementRenderState(new WorkshopLinework(rows, new Matrix3x2f(g.pose()).translate(x,y), clip, bounds));
    }
}
