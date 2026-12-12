package dev.beatjapgun.checks;

import static dev.beatjapgun.checks.EmplacementClientChecks.center;

import dev.beatjap.Beatjap;
import dev.beatjap.content.AmmoCrateBlockEntity;
import dev.beatjap.content.BeatjapContent;
import dev.beatjap.recruit.PlayerRecruitData;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.client.FactionSoldierRenderer;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementCrew;
import dev.beatjapgun.emplaced.client.EmplacementModel;
import dev.beatjapgun.emplaced.client.EmplacementRenderer;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import net.minecraft.client.Minecraft;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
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
import net.neoforged.neoforge.capabilities.EntityCapability;

@EventBusSubscriber(modid = "beatjapgun_checks", value = Dist.CLIENT)
public final class CrewPoseClientChecks {
    private enum Step { START, SELECT, DUTY, SIDE, BOW, REFRESH, CLEAR, OFFER, SOLO, RETURN, PRIORITY, RECOVER, TURN, RECALL, IDLE, SAVING }
    private static Step step = Step.START;
    private static int guardId, helperId, targetId, fov, ticks;
    private static final RandomSource RANDOM = RandomSource.create(0);
    private static final EntityCapability<Consumer, BooleanSupplier> RESPONSE =
            EntityCapability.create(Identifier.parse("beatjap:soldier_suppression"), Consumer.class, BooleanSupplier.class);
    private static final Identifier AMMO = Armory.id("item/rifle_ammo");
    private static View wide, slim;

    private record View(float width, float yaw, float head, float right, float left, Identifier item, String notice) {
        boolean offering() {
            return Math.abs(right + 66) < .1 && Math.abs(left + 66) < .1 && AMMO.equals(item);
        }

        boolean bowed() {
            return Math.abs(head - 43) < .1 && Math.abs(right + 39) < .1 && item == null;
        }
    }

    @SubscribeEvent
    public static void rendered(RenderLivingEvent.Post<?, ?, ?> event) {
        if (!ArmoryClientChecks.checkingCrewPoses() || !(event.getRenderer() instanceof FactionSoldierRenderer renderer)
                || !(event.getRenderState() instanceof FactionSoldierRenderer.State state)) return;
        var model = renderer.getModel();
        var arm = model.rightArm.getRandomCube(RANDOM);
        var item = state.rightHandItemState;
        var view = new View(arm.maxX - arm.minX, state.bodyRot, (float) Math.toDegrees(model.head.xRot),
                (float) Math.toDegrees(model.rightArm.xRot), (float) Math.toDegrees(model.leftArm.xRot),
                item.isEmpty() ? null : item.pickParticleMaterial(RANDOM).sprite().contents().name(),
                state.nameTag == null ? "" : state.nameTag.getString());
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
                var server = client.getSingleplayerServer();
                server.execute(() -> {
                    // Space the two actors within their assigned blocks for a clear view of both hands.
                    var actor = server.overworld().getEntity(helperId);
                    actor.snapTo(Vec3.atBottomCenterOf(center).add(-1.2, 0, 1.38));
                    actor.setDeltaMovement(actor.getDeltaMovement().multiply(0, 1, 0));
                });
                advance(Step.SIDE);
            }
            case SIDE -> {
                if (ticks == 7) camera(client, pair.add(4.35, 2.02, -.85), pair.add(.1, 1.08, 0), 34);
                if (ticks < 14) return;
                if (!station.guarded() || wide.width != 4 || slim.width != 3 || !atRest()
                        || !"驻守".equals(slim.notice) || !originalItems(guard, helper))
                    throw new AssertionError("Expected guard and empty standby, got " + wide + " / " + slim);
                picture(client, "duty", () -> {
                    camera(client, pair.add(3.65, 1.86, -1.44), pair.add(.08, 1.15, 0), 34);
                    suppress(client);
                    advance(Step.BOW);
                });
            }
            case BOW -> {
                if (ticks < 13) return;
                if (!guard.isAttackPaused() || !wide.bowed() || helper.isAttackPaused() || Math.abs(slim.right) > 8)
                    throw new AssertionError("Expected only the suppressed guard to bow " + wide + " / " + slim);
                suppress(client);
                advance(Step.REFRESH);
            }
            case REFRESH -> {
                if (!guard.isAttackPaused() || !wide.bowed()) throw new AssertionError("Bow restarted on refresh " + wide);
                if (ticks < 7) return;
                picture(client, "bow", () -> advance(Step.CLEAR));
            }
            case CLEAR -> {
                if (guard.isAttackPaused() || helper.getOrderNotice() != null || !atRest()) return;
                camera(client, pair.add(3.25, 1.75, -1.46), pair.add(.18, 1.12, .12), 31);
                stock(client);
                advance(Step.OFFER);
            }
            case OFFER -> {
                if (!station.reloading()) {
                    ticks = 0;
                    return;
                }
                if (ticks < 13) return;
                if (!slim.offering() || wide.item != null || Math.abs(wide.right + 48) > .1 || !originalItems(guard, helper))
                    throw new AssertionError("Missing two-handed stock item " + wide + " / " + slim);
                picture(client, "offer", () -> {
                    camera(client, pair.add(4.15, 1.97, -.68), pair.add(.1, 1.06, 0), 35);
                    changeAssistant(client, false);
                    advance(Step.SOLO);
                });
            }
            case SOLO -> {
                if (ticks < 14) return;
                if (station.assisted() || !station.reloading() || !wide.offering() || !appleInHand())
                    throw new AssertionError("Recall did not switch to solo pickup " + wide + " / " + slim);
                picture(client, "solo", () -> {
                    changeAssistant(client, true);
                    advance(Step.RETURN);
                });
            }
            case RETURN -> {
                if (!station.assisted() || ticks < 7) return;
                if (!wide.offering() || slim.item != null)
                    throw new AssertionError("The returning assistant stole an active transfer " + wide + " / " + slim);
                suppress(client);
                advance(Step.PRIORITY);
            }
            case PRIORITY -> {
                if (ticks < 13) return;
                if (!station.reloading() || !guard.isAttackPaused() || !wide.bowed() || slim.item != null)
                    throw new AssertionError("Heavy suppression must override pickup " + wide + " / " + slim);
                advance(Step.RECOVER);
            }
            case RECOVER -> {
                if (station.reloading() || guard.isAttackPaused() || helper.getOrderNotice() != null) return;
                if (station.rounds() != 3 || !atRest() || !originalItems(guard, helper))
                    throw new AssertionError("Transfer did not return to duty " + wide + " / " + slim);
                picture(client, "guard", () -> turn(client));
            }
            case TURN -> {
                if (station.rounds() == 3) {
                    if (ticks > 60) throw new AssertionError("Guard did not react to the off-camera target");
                    return;
                }
                if (client.level.getGameTime() - station.lastShot() < 9) return;
                var look = station.clientGuardLook();
                var pose = renderedStation(client, station);
                if (station.clientGuardId() != guardId || look == null || Math.abs(pose.yaw() - 45) > 2
                        || Mth.degreesDifferenceAbs(look.y, wide.yaw) > .1
                        || Mth.degreesDifferenceAbs(wide.yaw, pose.facing().toYRot() - pose.yaw()) > .1
                        || look.x < 1 || Math.abs(look.x + pose.pitch()) > .1 || Math.abs(wide.head - 4 - look.x) > .1
                        || !atRest() || !originalItems(guard, helper))
                    throw new AssertionError("Expected synced turn from the guard, got " + pose + " / " + wide);
                picture(client, "turn", () -> recall(client));
            }
            case RECALL -> {
                if (station.occupied() || station.assisted() || ticks < 15) return;
                if (!"跟随".equals(wide.notice) || !"跟随".equals(slim.notice) || Math.abs(wide.right) > 8
                        || !Identifier.parse("minecraft:item/bread").equals(wide.item) || !appleInHand() || !originalItems(guard, helper))
                    throw new AssertionError("Recall did not restore idle hands " + wide + " / " + slim);
                var pose = renderedStation(client, station);
                if (station.clientGuardLook() != null || pose.yaw() != 0 || pose.pitch() != 0)
                    throw new AssertionError("Recall left the station turned " + pose);
                picture(client, "recall", () -> advance(Step.IDLE));
            }
            case IDLE -> {
                if (guard.getOrderNotice() != null || helper.getOrderNotice() != null) return;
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
            guard.snapTo(at.add(-1, 0, 0));
            guard.setDeltaMovement(guard.getDeltaMovement().multiply(0, 1, 0));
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

    private static boolean atRest() {
        return wide.item == null && slim.item == null && Math.abs(slim.right) <= 8
                && Math.abs(wide.right + 48) <= .1 && Math.abs(wide.left + 26) <= .1;
    }

    private static boolean originalItems(Mob guard, Mob helper) {
        return ItemStack.matches(guard.getMainHandItem(), new ItemStack(Items.BREAD))
                && ItemStack.matches(helper.getMainHandItem(), new ItemStack(Items.APPLE));
    }

    private static boolean appleInHand() {
        return Identifier.parse("minecraft:item/apple").equals(slim.item);
    }

    private static void suppress(Minecraft client) {
        var server = client.getSingleplayerServer();
        server.execute(() -> {
            var soldier = (FactionSoldier) server.overworld().getEntity(guardId);
            var order = EmplacementCrew.of(soldier);
            @SuppressWarnings("unchecked")
            Consumer<Vec3> response = soldier.getCapability(RESPONSE, order::onDuty);
            response.accept(Vec3.atCenterOf(center.east(3)));
            if (!soldier.isAttackPaused()) throw new AssertionError("Server did not pause the guard");
        });
    }

    private static void stock(Minecraft client) {
        var server = client.getSingleplayerServer();
        var owner = client.player.getUUID();
        server.execute(() -> {
            var level = server.overworld();
            var pos = center.north();
            var block = BeatjapContent.AMMO_CRATE.get();
            level.setBlockAndUpdate(pos, block.defaultBlockState());
            block.setPlacedBy(level, pos, level.getBlockState(pos), server.getPlayerList().getPlayer(owner), new ItemStack(block));
            var crate = (AmmoCrateBlockEntity) level.getBlockEntity(pos);
            crate.setItem(0, Armory.RIFLE_AMMO.toStack(3));
        });
    }

    private static void changeAssistant(Minecraft client, boolean returning) {
        var server = client.getSingleplayerServer();
        var owner = client.player.getUUID();
        server.execute(() -> {
            var level = server.overworld();
            var station = (EmplacementBlockEntity) level.getBlockEntity(center);
            var player = server.getPlayerList().getPlayer(owner);
            var helper = (Mob) level.getEntity(helperId);
            var crate = (AmmoCrateBlockEntity) level.getBlockEntity(center.north());
            if (station.supplyingSoldier() != (returning ? level.getEntity(guardId) : helper)
                    || crate.getItem(0).getCount() != 3 || station.rounds() != 0)
                throw new AssertionError("Wrong server supplier or early payment");
            toggle(player, helper);
            if (returning) station.interact(player);
            else if (station.reloading()) throw new AssertionError("Recall did not cancel the assistant's transfer");
        });
    }

    private static EmplacementModel.Pose renderedStation(Minecraft client, EmplacementBlockEntity station) {
        var renderer = client.getBlockEntityRenderDispatcher().getRenderer(station);
        var state = renderer.createRenderState();
        renderer.extractRenderState(station, state, 0, client.player.getEyePosition(), null);
        return ((EmplacementRenderer.State) state).pose();
    }

    private static void turn(Minecraft client) {
        var at = Vec3.atBottomCenterOf(center);
        camera(client, at.add(3.3, 2.58, 2.85), at.add(-.35, .9, .1), 31);
        var server = client.getSingleplayerServer();
        server.execute(() -> {
            var level = server.overworld();
            var guard = (Mob) level.getEntity(guardId);
            var crate = (AmmoCrateBlockEntity) level.getBlockEntity(center.north());
            if (!crate.isEmpty() || !originalItems(guard, (Mob) level.getEntity(helperId)))
                throw new AssertionError("Expected only the crate to pay for the transfer");
            level.removeBlock(center.north(), false);
            // Place a stationary target off camera, 45 degrees from the block's initial facing.
            var target = Beatjap.PUPPET_SOLDIER.get().create(level, EntitySpawnReason.LOAD);
            target.setNoAi(true);
            target.snapTo(at.add(5, 0, -6));
            level.addFreshEntity(target);
            targetId = target.getId();
        });
        advance(Step.TURN);
    }

    private static void recall(Minecraft client) {
        var server = client.getSingleplayerServer();
        var owner = client.player.getUUID();
        server.execute(() -> {
            var level = server.overworld();
            var target = level.getEntity(targetId);
            if (target != null) target.discard();
            var guard = (Mob) level.getEntity(guardId);
            var player = server.getPlayerList().getPlayer(owner);
            toggle(player, guard);
            if (EmplacementCrew.of(guard) != null) throw new AssertionError("Owner could not recall guard at " + guard.position());
        });
        advance(Step.RECALL);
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
