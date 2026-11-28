package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.client.JapaneseSoldierRenderer;
import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.drying.DryingRackBlock;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import javax.imageio.ImageIO;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.renderer.block.BlockAndTintGetter;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.client.renderer.texture.MissingTextureAtlasSprite;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.resources.language.ClientLanguage;
import net.minecraft.client.resources.model.sprite.SpriteId;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderLivingEvent;

@EventBusSubscriber(modid = "regionmemes_checks", value = Dist.CLIENT)
public final class ClientChecks {
    private static final Identifier UNIFORM = Identifier.fromNamespaceAndPath("beatjap", "textures/entity/japanese_soldier.png");
    private static final Identifier GAS_MASK = Identifier.fromNamespaceAndPath("beatjap", "textures/entity/gas_mask.png");
    private static final String WORLD = "soldier-render-check";
    private static boolean opening, spawned, renderedInfantry, renderedGasSoldier, capturing;
    private static int ticks;
    private static String renderFailure;

    @SubscribeEvent
    public static void onRender(RenderLivingEvent.Post<?, ?, ?> event) {
        var state = event.getRenderState();
        boolean gasSoldier = state.entityType == Beatjap.JAPANESE_GAS_SOLDIER.get();
        if (!gasSoldier && state.entityType != Beatjap.JAPANESE_SOLDIER.get()) return;
        if (event.getRenderer() instanceof JapaneseSoldierRenderer renderer &&
                state instanceof HumanoidRenderState humanoid && UNIFORM.equals(renderer.getTextureLocation(humanoid))) {
            if (gasSoldier) {
                renderedGasSoldier = true;
            } else {
                renderedInfantry = true;
            }
        } else {
            renderFailure = "Soldier drawn by " + event.getRenderer().getClass().getName();
        }
    }

    @SubscribeEvent
    public static void onTick(ClientTickEvent.Post event) throws Exception {
        var client = Minecraft.getInstance();
        if (!client.isGameLoadFinished()) return;
        if (++ticks > 2400) throw new AssertionError("Timed out waiting for an in-world soldier frame");
        if (renderFailure != null) throw new AssertionError(renderFailure);
        if (!opening && client.gui.overlay() == null) {
            opening = true;
            verifyAssets(client);
            client.options.pauseOnLostFocus = false;
            var settings = new LevelSettings(WORLD, GameType.CREATIVE, LevelSettings.DifficultySettings.DEFAULT,
                    true, WorldDataConfiguration.DEFAULT);
            client.createWorldOpenFlows().createFreshLevel(WORLD + "-" + UUID.randomUUID(), settings,
                    WorldOptions.testWorldWithRandomSeed(), WorldPresets::createTestWorldDimensions, client.gui.screen());
        } else if (!spawned && client.player != null && client.level != null && client.gui.screen() == null) {
            spawned = true;
            float yaw = client.player.getYRot();
            client.player.setXRot(0.0F);
            Vec3 at = client.player.position().add(Vec3.directionFromRotation(0, yaw).scale(3));
            Vec3 side = Vec3.directionFromRotation(0, yaw + 90).scale(0.75);
            var server = client.getSingleplayerServer();
            server.execute(() -> {
                var level = server.overworld();
                placeSoldier(level, Beatjap.JAPANESE_SOLDIER.get().create(level, EntitySpawnReason.COMMAND), at.subtract(side), yaw + 180);
                placeSoldier(level, Beatjap.JAPANESE_GAS_SOLDIER.get().create(level, EntitySpawnReason.COMMAND), at.add(side), yaw + 180);
            });
        } else if (renderedInfantry && renderedGasSoldier && !capturing && client.gui.screen() == null) {
            capturing = true;
            Path report = Path.of(System.getProperty("regionmemes.checkReport"));
            Screenshot.takeScreenshot(client.gameRenderer.mainRenderTarget(), image -> {
                try (image) {
                    image.writeToFile(report.resolveSibling("soldier-in-game.png"));
                    Files.writeString(report, "PASS: both in-world soldiers used " + UNIFORM +
                            "; gas mask texture, spawn egg model, Chinese names, food sprites and all five rack states loaded.\n");
                } catch (Exception problem) {
                    throw new IllegalStateException(problem);
                } finally {
                    client.execute(client::stop);
                }
            });
        }
    }

    private static void placeSoldier(ServerLevel level, Mob soldier, Vec3 at, float yaw) {
        soldier.snapTo(at.x, at.y, at.z, yaw, 0);
        soldier.setYHeadRot(yaw);
        soldier.setNoAi(true);
        soldier.setNoGravity(true);
        level.addFreshEntity(soldier);
    }

    private static void verifyAssets(Minecraft client) throws Exception {
        var zh = ClientLanguage.loadFrom(client.getResourceManager(), List.of("en_us", "zh_cn"), false);
        var models = client.getModelManager();
        var egg = Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "japanese_gas_soldier_spawn_egg");
        if (!"日本毒气兵刷怪蛋".equals(zh.getOrDefault("item.beatjap.japanese_gas_soldier_spawn_egg", "")) ||
                models.getItemModel(egg) instanceof MissingItemModel) throw new AssertionError("Name/model: " + egg);
        for (String[] entry : new String[][]{
                {"drying_rack", "block", "熏干架"}, {"stinky_fish", "item", "东北臭鱼"}, {"cured_meat", "item", "腊肉"}}) {
            String path = entry[0];
            var id = Identifier.fromNamespaceAndPath("regional_memes", path);
            if (!entry[2].equals(zh.getOrDefault(entry[1] + ".regional_memes." + path, "")) ||
                    models.getItemModel(id) instanceof MissingItemModel) throw new AssertionError("Name/model: " + id);
            if (entry[1].equals("item")) {
                var texture = id.withPrefix("item/");
                var sprite = client.getAtlasManager().get(new SpriteId(TextureAtlas.LOCATION_ITEMS, texture)).contents();
                if (!sprite.name().equals(texture) || sprite.width() != 16 || sprite.height() != 16) {
                    throw new AssertionError("Item sprite: " + id);
                }
            }
        }
        var blockModels = models.getBlockStateModelSet();
        for (var state : RegionalMemes.DRYING_RACK.get().getStateDefinition().getPossibleStates()) {
            var parts = new ArrayList<BlockStateModelPart>();
            blockModels.get(state).collectParts(BlockAndTintGetter.EMPTY, BlockPos.ZERO, state, RandomSource.create(0), parts);
            int expected = state.getValue(DryingRackBlock.LOAD) == DryingRackBlock.Load.EMPTY ? 1 : 2;
            boolean missingTexture = parts.stream().anyMatch(part -> part.particleMaterial().sprite().contents().name()
                    .equals(MissingTextureAtlasSprite.getLocation()));
            if (parts.size() != expected || parts.contains(models.getMissingModels().blockPart()) || missingTexture) {
                throw new AssertionError("Missing rack geometry: " + state);
            }
        }
        checkTexture(client, UNIFORM, 64, 64);
        checkTexture(client, GAS_MASK, 32, 8);
    }

    private static void checkTexture(Minecraft client, Identifier texture, int width, int height) throws Exception {
        try (var input = client.getResourceManager().open(texture)) {
            var image = ImageIO.read(input);
            if (image == null || image.getWidth() != width || image.getHeight() != height) {
                throw new AssertionError("Entity texture: " + texture);
            }
        }
    }
}
