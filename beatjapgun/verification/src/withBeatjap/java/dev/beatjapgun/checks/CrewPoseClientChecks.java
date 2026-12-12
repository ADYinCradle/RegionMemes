package dev.beatjapgun.checks;

import static dev.beatjapgun.checks.EmplacementClientChecks.center;

import dev.beatjap.Beatjap;
import dev.beatjap.recruit.PlayerRecruitData;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.client.CrewPoses;
import dev.beatjap.soldier.client.FactionSoldierRenderer;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementCrew;
import net.minecraft.client.Minecraft;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.ProblemReporter;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderLivingEvent;

@EventBusSubscriber(modid = "beatjapgun_checks", value = Dist.CLIENT)
public final class CrewPoseClientChecks {
    private enum Step { START, SELECT, DUTY, SIDE, BOW, OFFER, RECOVER, IDLE, SAVING }
    private static Step step = Step.START;
    private static int guardId, helperId, fov, ticks;
    private static final RandomSource RANDOM = RandomSource.create(0);
    private static final Identifier PACKET = Identifier.parse("beatjap:item/o2_nationalist_first_aid_packet");
    private static View wide, slim;

    private record View(float width, float head, float right, float left, Identifier item) {}

    @SubscribeEvent
    public static void rendered(RenderLivingEvent.Post<?, ?, ?> event) {
        if (!ArmoryClientChecks.checkingCrewPoses() || !(event.getRenderer() instanceof FactionSoldierRenderer renderer)
                || !(event.getRenderState() instanceof FactionSoldierRenderer.State state)) return;
        var model = renderer.getModel();
        var arm = model.rightArm.getRandomCube(RANDOM);
        var item = state.rightHandItemState;
        var view = new View(arm.maxX - arm.minX, (float) Math.toDegrees(model.head.xRot),
                (float) Math.toDegrees(model.rightArm.xRot), (float) Math.toDegrees(model.leftArm.xRot),
                item.isEmpty() ? null : item.pickParticleMaterial(RANDOM).sprite().contents().name());
        if (state.entityType == Beatjap.NATIONALIST_SOLDIER.get()) wide = view;
        if (state.entityType == Beatjap.JAPANESE_SOLDIER.get()) slim = view;
    }

    @SubscribeEvent
    public static void tick(ClientTickEvent.Post event) {
        if (!ArmoryClientChecks.checkingCrewPoses() || step == Step.SAVING) return;
        var client = Minecraft.getInstance();
        if (step == Step.START) {
            step = Step.SAVING;
            prepare(client);
            return;
        }
        var station = (EmplacementBlockEntity) client.level.getBlockEntity(center);
        var guard = (FactionSoldier) client.level.getEntity(guardId);
        var helper = (FactionSoldier) client.level.getEntity(helperId);
        if (guard == null || helper == null || wide == null || slim == null) return;
        var pair = guard.position().lerp(helper.position(), .5);
        ticks++;
        switch (step) {
            case SELECT -> {
                if (!EmplacementCrew.selecting(client.player) || slim.item == null) return;
                var server = client.getSingleplayerServer();
                var owner = client.player.getUUID();
                server.execute(() -> {
                    var target = (EmplacementBlockEntity) server.overworld().getBlockEntity(center);
                    target.interact(server.getPlayerList().getPlayer(owner));
                    var order = target.crew(EmplacementCrew.Role.ASSISTANT);
                    if (order == null || order.onDuty()) throw new AssertionError("Expected an assistant walking to the post");
                });
                advance(Step.DUTY);
            }
            case DUTY -> {
                if (!station.assisted()) {
                    if (slim.item == null) throw new AssertionError("Walking helper lost the held item");
                    return;
                }
                if (helper.getOrderNotice() != null || ticks < 20) return;
                if (!station.guarded() || wide.width != 4 || slim.width != 3 || wide.item != null || slim.item != null
                        || Math.abs(wide.right + 48) > .1 || Math.abs(wide.left + 26) > .1 || Math.abs(slim.right) > 8
                        || !guard.getMainHandItem().is(Items.BREAD) || !helper.getMainHandItem().is(Items.APPLE))
                    throw new AssertionError("Expected guard and empty standby, got " + wide + " / " + slim);
                camera(client, pair.add(4.1, 1.58, -1.9), pair.add(.18, .96, 0), 31);
                advance(Step.SIDE);
            }
            case SIDE -> {
                if (ticks < 6) return;
                picture(client, "duty", () -> {
                    var at = guard.position();
                    camera(client, at.add(1.65, 1.26, -2.5), at.add(.35, 1.15, 0), 32);
                    CrewPoses.play(guard, CrewPoses.Action.BOW, 16);
                    advance(Step.BOW);
                });
            }
            case BOW -> {
                if (ticks < 13) return;
                if (Math.abs(wide.head - 43) > .1 || Math.abs(wide.right + 39) > .1 || wide.item != null)
                    throw new AssertionError("Missing bow " + wide);
                picture(client, "bow-demo", () -> {
                    var at = helper.position();
                    camera(client, at.add(2.9, 1.44, -.32), at.add(.2, 1.14, -.16), 33);
                    CrewPoses.play(helper, CrewPoses.Action.OFFER, 22);
                    advance(Step.OFFER);
                });
            }
            case OFFER -> {
                if (ticks < 14) return;
                if (Math.abs(slim.right + 66) > .1 || Math.abs(slim.left + 66) > .1 || !PACKET.equals(slim.item))
                    throw new AssertionError("Missing two-handed offer " + slim);
                picture(client, "offer-demo", () -> {
                    camera(client, pair.add(3.8, 1.45, 2.3), pair.add(.15, .96, 0), 32);
                    advance(Step.RECOVER);
                });
            }
            case RECOVER -> {
                if (ticks < 30) return;
                if (slim.item != null || Math.abs(slim.right) > 8 || Math.abs(wide.right + 48) > .1)
                    throw new AssertionError("Demos did not return to duty " + wide + " / " + slim);
                picture(client, "guard", () -> recall(client));
            }
            case IDLE -> {
                if (station.occupied() || station.assisted() || guard.getOrderNotice() != null || ticks < 15) return;
                if (Math.abs(wide.right) > 8 || wide.item == null || slim.item == null || PACKET.equals(slim.item))
                    throw new AssertionError("Recall did not restore idle hands " + wide + " / " + slim);
                picture(client, "idle", () -> finish(client));
            }
        }
    }

    private static void prepare(Minecraft client) {
        var server = client.getSingleplayerServer();
        var owner = client.player.getUUID();
        fov = client.options.fov().get();
        client.gui.hud.toggle();
        var at = Vec3.atBottomCenterOf(center);
        camera(client, at.add(2.5, 1.65, -2), at.add(-1.7, .95, 1), 36);
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(owner);
            // The only slim unit is registered on a type excluded from peaceful worlds.
            server.setDifficulty(Difficulty.NORMAL, false);
            PlayerRecruitData.setFaction(player, SoldierFaction.GUO);
            var level = player.level();
            var station = (EmplacementBlockEntity) level.getBlockEntity(center);
            var guard = station.crew(EmplacementCrew.Role.OPERATOR).soldier();
            guard.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BREAD));
            var helper = Beatjap.JAPANESE_SOLDIER.get().create(level, EntitySpawnReason.LOAD);
            var tag = new CompoundTag();
            tag.putString("unit", "beatjap:ri_miku");
            helper.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), tag));
            helper.setOwner(owner);
            helper.snapTo(at.add(-2.65, 0, 2.1), -110, 0);
            helper.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.APPLE));
            level.addFreshEntity(helper);
            toggle(player, helper);
            client.execute(() -> {
                guardId = guard.getId();
                helperId = helper.getId();
                advance(Step.SELECT);
            });
        });
    }

    private static void toggle(ServerPlayer player, Mob soldier) {
        player.setShiftKeyDown(true);
        player.interactOn(soldier, InteractionHand.MAIN_HAND, Vec3.ZERO);
        player.setShiftKeyDown(false);
    }

    private static void recall(Minecraft client) {
        var server = client.getSingleplayerServer();
        var owner = client.player.getUUID();
        server.execute(() -> {
            var guard = (Mob) server.overworld().getEntity(guardId);
            var player = server.getPlayerList().getPlayer(owner);
            toggle(player, guard);
            if (EmplacementCrew.of(guard) != null) throw new AssertionError("Owner could not recall guard at " + guard.position());
        });
        advance(Step.IDLE);
    }

    private static void camera(Minecraft client, Vec3 eye, Vec3 focus, int zoom) {
        client.options.fov().set(zoom);
        EmplacementClientChecks.camera(client, eye.add(0, -EntityTypes.ARMOR_STAND.getDimensions().eyeHeight(), 0), focus);
    }

    private static void advance(Step next) {
        ticks = 0;
        step = next;
    }

    private static void picture(Minecraft client, String name, Runnable next) {
        step = Step.SAVING;
        ArmoryClientChecks.picture(client, "crew-" + name + ".png", next);
    }

    private static void finish(Minecraft client) {
        client.setCameraEntity(client.player);
        client.gui.hud.toggle();
        client.options.fov().set(fov);
        var server = client.getSingleplayerServer();
        server.execute(() -> {
            var level = server.overworld();
            level.getEntity(guardId).discard();
            level.getEntity(helperId).discard();
            level.removeBlock(center, false);
            server.setDifficulty(Difficulty.PEACEFUL, false);
        });
        ArmoryClientChecks.crewPosesPassed(client);
    }
}
