package dev.regionalmemes.humor;

import java.util.Comparator;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import java.util.stream.LongStream;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.ItemTags;
import net.minecraft.util.Prediction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.attachment.IAttachmentHolder;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

final class FeudRules {
    private static final String CONFISCATED = "confiscated";
    private static final String PENDING_RELIC = "regional_memes:r28/pending_relic";
    private static final Map<ServerLevel, Runtime> LEVELS = new WeakHashMap<>();

    private record Crossing(Village.Id village, double side, long sampled, long barredUntil) {}
    private record Offer(Identifier rule, UUID player, long expires, Item item, String accepted,
                         String declined, String result, int speechTicks) {}
    private record Theft(Identifier rule, Village village, UUID owner, BlockPos fruit, long expires,
                         String thiefLine, String ownerLine, boolean picked, BlockPos pendingStand) {}
    private record Excavation(Identifier template, double chance, double tombChance, String line) {}
    private record Confiscation(Identifier rule, Village village, UUID villager, InteractionHand hand,
                                ItemStack pick, long expires, String line) {}

    private static final class Runtime {
        final Map<UUID, Crossing> crossings = new HashMap<>();
        final Map<UUID, Offer> offers = new HashMap<>();
        final Map<UUID, Theft> thefts = new HashMap<>();
        final Map<UUID, Confiscation> confiscations = new HashMap<>();
    }

    private static Runtime runtime(ServerLevel level) { return LEVELS.computeIfAbsent(level, key -> new Runtime()); }

    static void register() {
        Meme.registerSpecial(Humor.id("return_to_quarter"), FeudRules::returnToQuarter);
        Meme.registerConfigured(Humor.id("levy_crops"), json -> {
            String line = json.string("line");
            return context -> FeudHarvest.collect(context, line);
        });
        Meme.registerSpecial(Humor.id("receive_crops"), FeudRules::capitalTick);
        Meme.registerConfigured(Humor.id("inspect_at_checkpoint"), json -> {
            int delay = json.integer("ticks", 200, 1, 1200);
            int cooldown = json.integer("cooldown", 1200, 1, 24000);
            String line = json.string("line");
            String notice = json.string("notice");
            return context -> inspect(context, delay, cooldown, line, notice);
        });
        Meme.registerConfigured(Humor.id("excavate_relic"), json -> {
            var params = new Excavation(json.id("template"), json.number("chance", .02, 0, 1),
                    json.number("tomb_chance", .005, 0, 1), json.string("line"));
            return context -> excavate(context, params);
        });
        NeoForge.EVENT_BUS.addListener(FeudRules::walkOnLanding);
        Meme.registerSpecial(Humor.id("ripen_mangoes"), FeudRules::ripen);
        Meme.registerConfigured(Humor.id("take_mango"), json -> {
            String thief = json.string("thief_line");
            String owner = json.string("owner_line");
            return context -> sendTourist(context, thief, owner);
        });
        Meme.registerConfigured(Humor.id("offer_interaction"), json -> {
            var item = Meme.item(json.id("item"));
            int duration = json.integer("ticks", 300, 20, 1200);
            int speech = json.integer("speech_ticks", 100, 20, 1200);
            String line = json.string("line");
            String prompt = json.string("prompt");
            String accepted = json.string("accepted");
            String declined = json.string("declined");
            String result = json.string("result");
            return context -> {
                if (context.player() != null && context.speaker() != null) {
                    offer(context, duration, new Offer(context.rule(), context.player().getUUID(),
                            context.level().getGameTime() + duration, item, accepted, declined, result, speech), line, prompt);
                }
            };
        });
    }

    private static void returnToQuarter(Meme.Context context) {
        var village = context.village();
        var site = FeudSites.site(village, context.rule());
        var home = site.getLong("return").map(BlockPos::of).orElse(null);
        var level = context.level();
        if (home == null || !Decoration.loaded(level, home)) return;
        var box = village.bounds();
        var area = new AABB(box.minX(), box.minY() - 3, box.minZ(), box.maxX() + 1, box.maxY() + 4, box.maxZ() + 1);
        for (var villager : level.getEntitiesOfClass(Villager.class, area, entity -> entity.isAlive()
                && !entity.isSleeping() && Humor.regionOf(entity).filter(FeudSites.SUBEI::equals).isPresent())) {
            var direction = Vec3.atBottomCenterOf(home).subtract(villager.position()).multiply(1, 0, 1).normalize();
            if (villager.getNavigation().isDone()
                    || (level.getGameTime() + villager.getId() * 20L) % 80 == 0) {
                // The walk must outlast the city tick area on the way to the hut.
                MemeEvents.walk(villager, home, .8F, 140);
            }
            villager.push(direction.scale(.25));
        }
    }

    private static void capitalTick(Meme.Context context) {
        FeudHarvest.deliver(context);
        var level = context.level();
        if (level.getGameTime() % 100 != 0) return;
        var site = FeudSites.site(context.village(), context.rule());
        var guard = FeudSites.guard(level, site);
        var checkpoint = site.getLong("checkpoint").map(BlockPos::of).orElse(null);
        if (guard != null && checkpoint != null && Decoration.loaded(level, checkpoint)
                && guard.distanceToSqr(Vec3.atBottomCenterOf(checkpoint)) > 25 && !guard.isTrading() && !guard.isSleeping()) {
            MemeEvents.walk(guard, checkpoint, .6F, 100);
        }
    }

    private static void inspect(Meme.Context context, int ticks, int cooldown, String line, String notice) {
        var level = context.level();
        var site = FeudSites.site(context.village(), context.rule());
        var station = site.getLong("checkpoint").map(BlockPos::of).orElse(null);
        if (station == null) return;
        var player = context.player();
        var delta = player.position().subtract(Vec3.atBottomCenterOf(station));
        if (delta.horizontalDistanceSqr() > 16 * 16 || Math.abs(delta.y) > 3) return;
        long now = level.getGameTime();
        double side = delta.x * site.getIntOr("direction_x", 0) + delta.z * site.getIntOr("direction_z", 0);
        var crossings = runtime(level).crossings;
        var previous = crossings.get(player.getUUID());
        long barred = previous == null ? 0 : previous.barredUntil;
        if (previous != null && context.village().id().equals(previous.village) && now - previous.sampled <= 40
                && now >= barred && previous.side > 0 && side <= 0 && delta.horizontalDistanceSqr() <= 9 * 9) {
            var guard = FeudSites.guard(level, site);
            if (guard != null && guard.distanceToSqr(player) <= 14 * 14) {
                player.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, ticks, 2, false, false, true));
                guard.getLookControl().setLookAt(player, 60, 60);
                HumorSpeech.say(level, guard, line, ticks);
                player.sendOverlayMessage(Component.translatable(notice));
                barred = now + cooldown;
            }
        }
        crossings.put(player.getUUID(), new Crossing(context.village().id(), side, now, barred));
    }

    private static void excavate(Meme.Context context, Excavation settings) {
        var player = context.player();
        if (context.block() == null || player == null || player.isCreative() || player.isSpectator()) return;
        var level = context.level();
        var siteKey = context.rule().withPrefix("tomb/");
        var site = context.village().state(siteKey);
        boolean artifact = context.chance(settings.chance);
        if (!site.getBooleanOr("opened", false) && context.chance(settings.tombChance) && deep(level, context.pos())
                && FeudSites.tomb(level, context.pos(), settings.template)) {
            site.putBoolean("opened", true);
            context.village().setState(siteKey, site);
            artifact = true;
        }
        if (!artifact) return;
        var relic = level.getRandom().nextBoolean() ? HumorItems.QIN_BRICK.toStack()
                : HumorItems.POTTERY_JAR.get().asItem().getDefaultInstance();
        var villager = context.speaker();
        var hand = player.getMainHandItem().is(ItemTags.PICKAXES) ? InteractionHand.MAIN_HAND : InteractionHand.OFF_HAND;
        var pick = player.getItemInHand(hand);
        var history = ((IAttachmentHolder) player).getExistingData(Humor.MEME_HISTORY);
        if (villager != null && !villager.isSleeping() && !villager.isTrading() && pick.is(ItemTags.PICKAXES)
                && !MemeEvents.remembered(context, CONFISCATED, Meme.Scope.GLOBAL_PLAYER)
                && history.filter(data -> data.contains(PENDING_RELIC)).isEmpty()) {
            ((IAttachmentHolder) player).getData(Humor.MEME_HISTORY).putBoolean(PENDING_RELIC, relic.is(HumorItems.QIN_BRICK.get()));
            runtime(level).confiscations.put(player.getUUID(), new Confiscation(context.rule(), context.village(),
                    villager.getUUID(), hand, pick, level.getGameTime() + 100, settings.line));
            MemeEvents.walk(villager, player.blockPosition(), .9F, 100);
        } else {
            player.getInventory().placeItemBackInInventory(relic, Prediction.SERVER_ONLY);
        }
    }

    private static ItemStack releaseRelic(ServerPlayer player) {
        var history = ((IAttachmentHolder) player).getExistingData(Humor.MEME_HISTORY).orElse(null);
        if (history == null || !history.contains(PENDING_RELIC)) return ItemStack.EMPTY;
        boolean brick = history.getBooleanOr(PENDING_RELIC, false);
        history.remove(PENDING_RELIC);
        return brick ? HumorItems.QIN_BRICK.toStack() : HumorItems.POTTERY_JAR.get().asItem().getDefaultInstance();
    }

    private static boolean approachRelic(ServerLevel level, UUID id, Confiscation pending) {
        if (!Humor.enabled(pending.rule) || level.getGameTime() >= pending.expires
                || !(level.getEntity(id) instanceof ServerPlayer player) || !player.isAlive() || player.isSpectator()
                || player.getItemInHand(pending.hand) != pending.pick
                || !(level.getEntity(pending.villager) instanceof Villager villager) || !villager.isAlive()
                || villager.isSleeping() || villager.isTrading() || villager.distanceToSqr(player) > 20 * 20) return false;
        if (villager.distanceToSqr(player) > 9 || !villager.hasLineOfSight(player)) {
            var navigation = villager.getNavigation();
            var target = player.blockPosition();
            if (navigation.isDone() || !target.equals(navigation.getTargetPos())) {
                MemeEvents.walk(villager, target, .9F, (int) (pending.expires - level.getGameTime()));
            }
            return true;
        }
        var context = new Meme.Context(pending.rule, level, pending.village, player, villager, null,
                player.blockPosition(), null, null, null);
        var relic = releaseRelic(player);
        if (relic.isEmpty()) return false;
        if (confiscate(villager, player, pending.hand, pending.pick, relic)) {
            MemeEvents.remember(context, CONFISCATED, Meme.Scope.GLOBAL_PLAYER, true);
            villager.getLookControl().setLookAt(player, 60, 60);
            HumorSpeech.say(level, villager, pending.line, 100);
        } else {
            player.getInventory().placeItemBackInInventory(relic, Prediction.SERVER_ONLY);
        }
        return false;
    }

    private static boolean confiscate(Villager villager, ServerPlayer player, InteractionHand hand,
            ItemStack pick, ItemStack relic) {
        var inventory = villager.getInventory();
        int toolSlot = -1;
        for (int i = 0; i < inventory.getContainerSize(); i++) {
            if (!inventory.getItem(i).isEmpty()) continue;
            if (toolSlot < 0) {
                toolSlot = i;
            } else {
                inventory.setItem(toolSlot, pick);
                inventory.setItem(i, relic);
                player.setItemInHand(hand, ItemStack.EMPTY);
                return true;
            }
        }
        return false;
    }

    private static boolean deep(ServerLevel level, BlockPos pos) {
        int sides = 0;
        for (var offset : new int[][] {{4, 0}, {-4, 0}, {0, 4}, {0, -4}}) {
            var surface = FeudSites.surface(level, pos.getX() + offset[0], pos.getZ() + offset[1]);
            if (surface != null && surface.getY() - pos.getY() >= 4) sides++;
        }
        return sides >= 2;
    }

    private static void ripen(Meme.Context context) {
        var level = context.level();
        if (level.getGameTime() % 100 != 0) return;
        var village = context.village();
        var key = context.rule().withPrefix("mango/");
        var picked = village.state(key);
        boolean changed = false;
        for (var raw : picked.keySet()) {
            if (picked.getLongOr(raw, Long.MAX_VALUE) > MemeEvents.day(level)) continue;
            var fruit = BlockPos.of(Long.parseLong(raw));
            if (!Decoration.loaded(level, fruit)) continue;
            var leaves = level.getBlockState(fruit);
            if (leaves.is(HumorItems.MANGO_LEAVES.get()) && leaves.getValue(LeavesBlock.PERSISTENT)) {
                level.setBlock(fruit, HumorItems.MANGO_FRUIT_LEAVES.get().withPropertiesOf(leaves), Block.UPDATE_ALL);
            }
            changed = true;
        }
        if (changed) {
            for (var raw : java.util.List.copyOf(picked.keySet())) {
                if (picked.getLongOr(raw, Long.MAX_VALUE) <= MemeEvents.day(level)
                        && Decoration.loaded(level, BlockPos.of(Long.parseLong(raw)))) picked.remove(raw);
            }
            village.setState(key, picked);
        }
    }

    private static void sendTourist(Meme.Context context, String thiefLine, String ownerLine) {
        var thief = context.speaker();
        var owner = context.other();
        if (thief == null || owner == null || thief.isBaby() || thief.isTrading() || owner.isTrading()) return;
        var level = context.level();
        var thefts = runtime(level).thefts;
        if (thefts.containsKey(thief.getUUID()) || !thief.getInventory().canAddItem(HumorItems.MANGO.toStack())) return;
        var site = FeudSites.site(context.village(), context.rule());
        var fruit = LongStream.of(site.getLongArray("fruit").orElse(new long[0])).mapToObj(BlockPos::of)
                .filter(pos -> Decoration.loaded(level, pos) && level.getBlockState(pos).is(HumorItems.MANGO_FRUIT_LEAVES.get()))
                .filter(pos -> thief.distanceToSqr(Vec3.atCenterOf(pos)) <= 24 * 24
                        && owner.distanceToSqr(Vec3.atCenterOf(pos)) <= 16 * 16)
                .min(Comparator.comparingDouble(pos -> thief.distanceToSqr(Vec3.atCenterOf(pos)))).orElse(null);
        if (fruit == null) return;
        var below = fruit.below(2);
        var stand = BlockPos.betweenClosedStream(below.offset(-1, -1, -1), below.offset(1, 0, 1))
                .filter(pos -> FeudSites.standing(level, pos)).map(BlockPos::immutable)
                .min(Comparator.comparingDouble(pos -> thief.distanceToSqr(Vec3.atCenterOf(pos)))).orElse(null);
        if (stand == null) return;
        // A newly spawned villager can clear WALK_TARGET before its first ground contact.
        boolean waitForGround = thief.tickCount <= 1 && !thief.onGround() && !thief.isInLiquid() && !thief.isPassenger();
        if (!waitForGround) MemeEvents.walk(thief, stand, .78F, 180);
        thefts.put(thief.getUUID(), new Theft(context.rule(), context.village(), owner.getUUID(),
                fruit, level.getGameTime() + 180, thiefLine, ownerLine, false, waitForGround ? stand : null));
    }

    private static void walkOnLanding(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        var runtime = LEVELS.get(level);
        if (runtime == null || runtime.thefts.isEmpty()) return;
        for (var entry : runtime.thefts.entrySet()) {
            var theft = entry.getValue();
            if (theft.pendingStand == null || !(level.getEntity(entry.getKey()) instanceof Villager thief)
                    || !thief.onGround()) continue;
            int remaining = (int) (theft.expires - level.getGameTime());
            if (remaining > 0 && !thief.isTrading() && Humor.enabled(theft.rule)) {
                MemeEvents.walk(thief, theft.pendingStand, .78F, remaining);
            }
            entry.setValue(new Theft(theft.rule, theft.village, theft.owner, theft.fruit, theft.expires,
                    theft.thiefLine, theft.ownerLine, false, null));
        }
    }

    private static Theft steal(ServerLevel level, UUID uuid, Theft theft) {
        if (level.getGameTime() >= theft.expires || !Humor.enabled(theft.rule)
                || !(level.getEntity(uuid) instanceof Villager thief) || !thief.isAlive() || thief.isTrading()
                || !(level.getEntity(theft.owner) instanceof Villager owner) || !owner.isAlive() || owner.isTrading()) return null;
        if (theft.picked) {
            if (owner.distanceToSqr(thief) > 24 * 24 || owner.distanceToSqr(thief) < 4) return null;
            MemeEvents.walk(owner, thief.blockPosition(), .78F, 30);
            return theft;
        }
        if (!Decoration.loaded(level, theft.fruit)) return null;
        var leaves = level.getBlockState(theft.fruit);
        if (!leaves.is(HumorItems.MANGO_FRUIT_LEAVES.get())) return null;
        if (thief.getEyePosition().distanceToSqr(Vec3.atCenterOf(theft.fruit)) > 9) return theft;
        var mango = HumorItems.MANGO.toStack();
        if (!thief.getInventory().canAddItem(mango)
                || !level.setBlock(theft.fruit, HumorItems.MANGO_LEAVES.get().withPropertiesOf(leaves), Block.UPDATE_ALL)) return null;
        var rest = thief.getInventory().addItem(mango);
        if (!rest.isEmpty()) thief.spawnAtLocation(level, rest);
        var key = theft.rule.withPrefix("mango/");
        var picked = theft.village.state(key);
        picked.putLong(Long.toString(theft.fruit.asLong()), MemeEvents.day(level) + 1);
        theft.village.setState(key, picked);
        HumorSpeech.say(level, thief, theft.thiefLine, 80);
        HumorSpeech.say(level, owner, theft.ownerLine, 80);
        MemeEvents.walkAway(thief, owner.position(), 100);
        MemeEvents.walk(owner, thief.blockPosition(), .78F, 30);
        return new Theft(theft.rule, theft.village, theft.owner, theft.fruit, level.getGameTime() + 100,
                theft.thiefLine, theft.ownerLine, true, null);
    }

    private static void offer(Meme.Context context, int duration, Offer offer, String line, String prompt) {
        var level = context.level();
        var villager = context.speaker();
        var player = context.player();
        var gap = player.position().subtract(villager.position()).multiply(1, 0, 1);
        if (gap.horizontalDistanceSqr() > 4) {
            var approach = BlockPos.containing(villager.position().add(gap.normalize().scale(1.2)));
            if (FeudSites.standing(level, approach)) MemeEvents.walk(villager, approach, .55F, Math.min(40, duration));
        }
        villager.getLookControl().setLookAt(player, 60, 60);
        runtime(level).offers.put(villager.getUUID(), offer);
        HumorSpeech.say(level, villager, line, offer.speechTicks);
        player.sendOverlayMessage(Component.translatable(prompt));
    }

    static boolean respond(ServerLevel level, ServerPlayer player, Villager villager) {
        var runtime = LEVELS.get(level);
        if (runtime == null) return false;
        var offer = runtime.offers.get(villager.getUUID());
        if (offer == null || !offer.player.equals(player.getUUID()) || !Humor.enabled(offer.rule)
                || level.getGameTime() >= offer.expires || !player.isWithinEntityInteractionRange(villager, 0)
                || !player.hasLineOfSight(villager)) return false;
        runtime.offers.remove(villager.getUUID());
        boolean declined = player.isShiftKeyDown();
        HumorSpeech.say(level, villager, declined ? offer.declined : offer.accepted, offer.speechTicks);
        if (declined) {
            MemeEvents.walkAway(villager, player.position(), 60);
        } else {
            player.getInventory().placeItemBackInInventory(new ItemStack(offer.item), Prediction.SERVER_ONLY);
            player.sendSystemMessage(Component.translatable(offer.result));
        }
        return true;
    }

    static void tick(ServerLevel level) {
        var runtime = LEVELS.get(level);
        if (runtime != null) runtime.confiscations.entrySet().removeIf(entry -> !approachRelic(level, entry.getKey(), entry.getValue()));
        for (var player : level.players()) {
            if (!player.isAlive() || runtime != null && runtime.confiscations.containsKey(player.getUUID())) continue;
            var relic = releaseRelic(player);
            if (!relic.isEmpty()) player.getInventory().placeItemBackInInventory(relic, Prediction.SERVER_ONLY);
        }
        if (runtime == null) return;
        long now = level.getGameTime();
        runtime.crossings.values().removeIf(visit -> now - visit.sampled > 40 && now >= visit.barredUntil);
        runtime.offers.entrySet().removeIf(entry -> {
            var offer = entry.getValue();
            return !Humor.enabled(offer.rule) || now >= offer.expires
                    || !(level.getEntity(offer.player) instanceof ServerPlayer player) || !player.isAlive() || player.isSpectator()
                    || !(level.getEntity(entry.getKey()) instanceof Villager villager) || !villager.isAlive()
                    || villager.distanceToSqr(player) > 25;
        });
        runtime.thefts.replaceAll((uuid, theft) -> steal(level, uuid, theft));
        runtime.thefts.values().removeIf(java.util.Objects::isNull);
    }

    private FeudRules() {}
}
