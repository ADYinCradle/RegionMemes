package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.client.FactionSoldierRenderer;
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
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.client.renderer.texture.MissingTextureAtlasSprite;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.resources.language.ClientLanguage;
import net.minecraft.client.resources.model.sprite.SpriteId;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderLivingEvent;

@EventBusSubscriber(modid = "regionmemes_checks", value = Dist.CLIENT)
public final class ClientChecks {
    private static final Identifier UNIFORM = Identifier.fromNamespaceAndPath("beatjap", "textures/entity/soldier/ri/rank_squad_leader.png");
    private static final Identifier SLIM_UNIFORM = Identifier.fromNamespaceAndPath("beatjap", "textures/entity/soldier/ri/ri_miku.png");
    private static final String WORLD = "soldier-render-check";
    private static boolean opening, spawned, rendered, slimRendered, capturing;
    private static int ticks;
    private static String renderFailure;

    @SubscribeEvent
    public static void onRender(RenderLivingEvent.Post<?, ?, ?> event) {
        var state = event.getRenderState();
        if (state.entityType != Beatjap.JAPANESE_SOLDIER.get()) return;
        if (!(event.getRenderer() instanceof FactionSoldierRenderer renderer) ||
                !(state instanceof FactionSoldierRenderer.State soldier)) {
            renderFailure = "Soldier drawn by " + event.getRenderer().getClass().getName();
            return;
        }
        var texture = renderer.getTextureLocation(soldier);
        boolean slim = SLIM_UNIFORM.equals(texture);
        if (slim ? slimRendered : rendered || !UNIFORM.equals(texture)) return;
        var arm = renderer.getModel().rightArm.getRandomCube(RandomSource.create(0));
        float width = arm.maxX - arm.minX;
        if (width != (slim ? 3 : 4)) renderFailure = "Unexpected arm width for " + texture + ": " + width;
        else if (slim) slimRendered = true;
        else rendered = true;
    }

    @SubscribeEvent
    public static void onTick(ClientTickEvent.Post event) throws Exception {
        var client = Minecraft.getInstance();
        if (!client.isGameLoadFinished()) return;
        if (++ticks > 2400) throw new AssertionError("Timed out waiting for soldier models or the skill book");
        if (renderFailure != null) throw new AssertionError(renderFailure);
        if (capturing) {
            SkillClientCheck.tick(client);
        } else if (!opening && client.gui.overlay() == null) {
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
            client.player.setXRot(8.0F);
            Vec3 at = client.player.position().add(Vec3.directionFromRotation(0, yaw).scale(3));
            Vec3 side = Vec3.directionFromRotation(0, yaw + 90).scale(0.65);
            var server = client.getSingleplayerServer();
            server.execute(() -> {
                var level = server.overworld();
                spawnSoldier(level, "regionmemes_checks:test_parts", at.add(side), yaw + 55);
                spawnSoldier(level, "beatjap:ri_miku", at.subtract(side), yaw + 175);
            });
        } else if (rendered && slimRendered && client.gui.screen() == null) {
            capturing = true;
            Path report = Path.of(System.getProperty("regionmemes.checkReport"));
            Screenshot.takeScreenshot(client.gameRenderer.mainRenderTarget(), image -> {
                try (image) {
                    image.writeToFile(report.resolveSibling("soldier-in-game.png"));
                    client.execute(() -> SkillClientCheck.open(client, report));
                } catch (java.io.IOException problem) {
                    throw new IllegalStateException(problem);
                }
            });
        }
    }

    static void finish(Path report) throws java.io.IOException {
        Files.writeString(report, "PASS: test_parts used wide arms and ri_miku used slim arms in-world. " +
                "Chinese names, item models, both food sprites and all five rack states loaded.\n" +
                "Field backpack model loaded from the built-in pack with its Chinese name.\n" +
                "Skill book opened at GUI scales 1 and 2, with allocation and reset confirmation synced.\n");
    }

    private static void spawnSoldier(ServerLevel level, String unit, Vec3 at, float yaw) {
        var soldier = Beatjap.JAPANESE_SOLDIER.get().create(level, EntitySpawnReason.COMMAND);
        var data = new CompoundTag();
        data.putString("unit", unit);
        soldier.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), data));
        soldier.snapTo(at.x, at.y, at.z, yaw, 0);
        soldier.setYBodyRot(yaw);
        soldier.setYHeadRot(yaw);
        soldier.setNoAi(true);
        soldier.setNoGravity(true);
        level.addFreshEntity(soldier);
    }

    private static void verifyAssets(Minecraft client) throws Exception {
        var zh = ClientLanguage.loadFrom(client.getResourceManager(), List.of("en_us", "zh_cn"), false);
        var packModel = Identifier.parse("sophisticatedbackpacks:models/block/backpack_base.json");
        var pack = client.getResourceManager().getResourceOrThrow(packModel).sourcePackId();
        if (!"mod/beatjap:resourcepacks/field_backpacks".equals(pack)
                || !"铁行军背包".equals(zh.getOrDefault("item.sophisticatedbackpacks.iron_backpack", ""))) {
            throw new AssertionError("Field backpack model or translation missing from " + pack);
        }
        var models = client.getModelManager();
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
        try (var input = client.getResourceManager().open(UNIFORM)) {
            var image = ImageIO.read(input);
            if (image == null || image.getWidth() != image.getHeight() || image.getWidth() % 64 != 0) {
                throw new AssertionError("Soldier uniform PNG");
            }
        }
    }
}
