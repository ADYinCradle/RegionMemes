package dev.beatjapgun.armory.client;

import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.renderpearl.api.pipeline.RenderPipeline;
import java.util.List;
import net.minecraft.client.gui.navigation.ScreenRectangle;
import net.minecraft.client.gui.render.TextureSetup;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.state.gui.GuiElementRenderState;
import org.joml.Matrix3x2fc;
import org.jspecify.annotations.Nullable;

record WorkshopLinework(List<WorkshopDrawing.Span> rows, Matrix3x2fc pose,
                        @Nullable ScreenRectangle scissorArea, ScreenRectangle bounds) implements GuiElementRenderState {
    @Override public RenderPipeline pipeline() { return RenderPipelines.GUI; }
    @Override public TextureSetup textureSetup() { return TextureSetup.noTexture(); }

    @Override public void buildVertices(VertexConsumer vertices) {
        for (var row : rows) {
            vertices.addVertexWith2DPose(pose, row.x(), row.y()).setColor(row.color());
            vertices.addVertexWith2DPose(pose, row.x(), row.y()+1).setColor(row.color());
            vertices.addVertexWith2DPose(pose, row.endX(), row.y()+1).setColor(row.color());
            vertices.addVertexWith2DPose(pose, row.endX(), row.y()).setColor(row.color());
        }
    }
}
