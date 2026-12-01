package dev.regionalmemes.humor;

import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.regionalmemes.RegionalMemes;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Prediction;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

public final class NanningProject {
    private static final Identifier RULE = Humor.id("r18");
    private static final int RECRUITS = 3;
    private static final int CAPACITY = 12;
    private static final long MAX_STAY = 3 * MemeEvents.DAY;
    private static final String LINE = "meme.regional_memes.r18.";
    private static final Map<ServerLevel, Activity> LEVELS = new WeakHashMap<>();
    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.ATTACHMENT_TYPES, RegionalMemes.MOD_ID);

    private record Custody(GlobalPos exit, List<ItemStack> items) {
        static final com.mojang.serialization.MapCodec<Custody> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                GlobalPos.CODEC.fieldOf("exit").forGetter(Custody::exit),
                ItemStack.CODEC.listOf().fieldOf("items").forGetter(Custody::items)
        ).apply(instance, Custody::new));
    }

    private static final java.util.function.Supplier<AttachmentType<Custody>> CUSTODY = ATTACHMENTS.register("project_custody",
            () -> AttachmentType.builder(() -> new Custody(GlobalPos.of(net.minecraft.world.level.Level.OVERWORLD, BlockPos.ZERO), List.of()))
                    .serialize(Custody.CODEC).copyOnDeath().build());

    private record Invitation(UUID guide, NanningHouse house, long until) {}
    private record Pupil(int arrivals, long clock, long entered) {}

    private static final class Activity {
        final Map<UUID, Invitation> invitations = new HashMap<>();
        final Map<BlockPos, Meeting> meetings = new HashMap<>();
    }

    private static final class Meeting {
        final NanningHouse house;
        final UUID guide;
        final Map<UUID, Pupil> pupils = new HashMap<>();
        final Set<UUID> seen = new HashSet<>();
        int arrivals;
        long lesson;

        Meeting(NanningHouse house, Villager guide, long lesson) {
            this.house = house;
            this.guide = guide.getUUID();
            this.lesson = lesson;
            seen.add(this.guide);
        }
    }

    static void register(IEventBus bus) {
        ATTACHMENTS.register(bus);
        Meme.registerSpecial(Humor.id("nanning_invitation"), NanningProject::invite);
    }

    private static boolean eligible(LivingEntity entity) {
        return entity.isAlive() && !entity.isSpectator() && !(entity instanceof ServerPlayer player && player.isCreative());
    }

    private static void invite(Meme.Context context) {
        var player = context.player();
        var guide = context.speaker();
        if (player == null || guide == null || guide.isBaby() || guide.isTrading() || !eligible(player)
                || player.hasData(CUSTODY)) return;
        var level = context.level();
        var stage = LEVELS.computeIfAbsent(level, key -> new Activity());
        if (stage.invitations.containsKey(player.getUUID()) || controlsAi(guide, level)) return;
        var house = NanningHouse.find(level, context.village(), guide.blockPosition(), pos -> !stage.meetings.containsKey(pos)
                && stage.invitations.values().stream().noneMatch(invitation -> invitation.house.door().equals(pos)));
        if (house == null || house.contains(player.blockPosition())) return;
        stage.invitations.put(player.getUUID(), new Invitation(guide.getUUID(), house, level.getGameTime() + 60 * 20));
        if (context.trade() != null) context.trade().denied = true;
        HumorSpeech.say(level, guide, LINE + "invite", 120);
    }

    static void tick(ServerLevel level) {
        var stage = LEVELS.get(level);
        long now = level.getGameTime();
        if (stage == null || now % 10 != 0) return;
        stage.invitations.entrySet().removeIf(entry -> escort(level, stage, entry.getKey(), entry.getValue()));
        stage.meetings.values().removeIf(meeting -> update(level, meeting));
    }

    private static boolean escort(ServerLevel level, Activity stage, UUID invited, Invitation invitation) {
        var house = invitation.house;
        if (!(level.getEntity(invitation.guide) instanceof Villager guide)) return true;
        if (!Humor.active(RULE) || level.getGameTime() >= invitation.until || !guide.isAlive()
                || !(level.getEntity(invited) instanceof ServerPlayer player) || !eligible(player) || player.hasData(CUSTODY)
                || guide.distanceToSqr(player) > 32 * 32 || !NanningHouse.doorAt(level, house.door())
                || !NanningHouse.standable(level, house.entrance()) || !NanningHouse.standable(level, house.exit())) {
            guide.getNavigation().stop();
            return true;
        }
        boolean inside = house.contains(guide.blockPosition());
        if (inside && house.contains(player.blockPosition())) {
            guide.getNavigation().stop();
            if (!level.isEmptyBlock(house.chest())
                    || !level.setBlock(house.chest(), Blocks.CHEST.defaultBlockState(), Block.UPDATE_ALL)
                    || !(level.getBlockEntity(house.chest()) instanceof ChestBlockEntity chest)) return true;
            HumorItems.nameChest(chest, LINE + "chest");
            chest.setChanged();
            var meeting = new Meeting(house, guide, MemeEvents.day(level));
            var bounds = new AABB(house.entrance()).inflate(8, 2, 8);
            level.getEntitiesOfClass(LivingEntity.class, bounds, entity -> entity != player && house.contains(entity.blockPosition()))
                    .forEach(entity -> meeting.seen.add(entity.getUUID()));
            admit(level, meeting, player, false);
            setDoor(level, house.door(), false);
            stage.meetings.put(house.door(), meeting);
            HumorSpeech.say(level, guide, LINE + "investment", 120);
        } else if (!inside && house.exit().distToCenterSqr(guide.position()) > 4) {
            var exit = Vec3.atBottomCenterOf(house.exit());
            guide.getNavigation().moveTo(exit.x, exit.y, exit.z, .70);
        } else {
            setDoor(level, house.door(), true);
            if (!inside) {
                var entrance = house.entryPoint();
                guide.getNavigation().moveTo(entrance.x, entrance.y, entrance.z, .70);
            }
        }
        return inside && stage.meetings.containsKey(house.door());
    }

    private static void setDoor(ServerLevel level, BlockPos pos, boolean open) {
        var state = level.getBlockState(pos);
        if (state.getBlock() instanceof DoorBlock door && state.getValue(DoorBlock.OPEN) != open) {
            door.setOpen(null, level, state, pos, open);
        }
    }

    private static void admit(ServerLevel level, Meeting meeting, LivingEntity entity, boolean move) {
        meeting.seen.add(entity.getUUID());
        meeting.pupils.put(entity.getUUID(), new Pupil(meeting.arrivals, level.getOverworldClockTime(), level.getGameTime()));
        if (move) moveTo(entity, meeting.house.entrance());
        if (entity instanceof ServerPlayer player) {
            player.closeContainer();
            var inventory = player.getInventory();
            var items = new ArrayList<ItemStack>();
            for (int i = 0; i < inventory.getContainerSize(); i++) {
                var stack = inventory.getItem(i);
                if (stack.is(Items.MAP) || stack.is(Items.FILLED_MAP) || stack.is(Items.COMPASS) || stack.is(Items.RECOVERY_COMPASS)) {
                    items.add(inventory.removeItemNoUpdate(i));
                }
            }
            // Ownership and contents travel with the player even while this room is unloaded.
            player.setData(CUSTODY, new Custody(GlobalPos.of(level.dimension(), meeting.house.exit()), List.copyOf(items)));
            inventory.setChanged();
            player.sendSystemMessage(Component.translatable(LINE + "rules", RECRUITS));
        }
    }

    private static boolean update(ServerLevel level, Meeting meeting) {
        var house = meeting.house;
        var host = level.getEntity(meeting.guide);
        boolean valid = Humor.active(RULE) && host instanceof Villager guide && guide.isAlive()
                && NanningHouse.doorAt(level, house.door()) && NanningHouse.standable(level, house.exit())
                && Decoration.loaded(level, house.chest()) && level.getBlockState(house.chest()).is(Blocks.CHEST);
        var pupils = meeting.pupils.entrySet().iterator();
        while (pupils.hasNext()) {
            var entry = pupils.next();
            if (!(level.getEntity(entry.getKey()) instanceof LivingEntity entity) || !entity.isAlive()) {
                pupils.remove();
                continue;
            }
            var pupil = entry.getValue();
            boolean inside = house.contains(entity.blockPosition()) || entity.blockPosition().equals(house.door());
            if (!valid || !inside || !eligible(entity) || meeting.arrivals - pupil.arrivals >= RECRUITS
                    || level.getOverworldClockTime() - pupil.clock >= MAX_STAY || level.getGameTime() - pupil.entered >= MAX_STAY) {
                pupils.remove();
                if (entity instanceof ServerPlayer player) returnCustody(player, inside);
                else if (inside && NanningHouse.standable(level, house.exit())) moveTo(entity, house.exit());
            }
        }
        if (meeting.pupils.isEmpty()) {
            if (Decoration.loaded(level, house.chest()) && level.getBlockEntity(house.chest()) instanceof ChestBlockEntity chest
                    && chest.isEmpty()) level.removeBlock(house.chest(), false);
            return true;
        }
        long day = MemeEvents.day(level);
        if (day > meeting.lesson && host instanceof Villager guide) {
            meeting.lesson = day;
            HumorSpeech.say(level, guide, LINE + ((day & 1) == 0 ? "investment" : "capital"), 120);
        }
        return false;
    }

    public static boolean controlsAi(Villager villager, ServerLevel level) {
        var stage = LEVELS.get(level);
        if (stage == null || !Humor.active(RULE)) return false;
        var id = villager.getUUID();
        return stage.invitations.values().stream().anyMatch(invitation -> invitation.guide.equals(id))
                || stage.meetings.values().stream().anyMatch(meeting -> meeting.guide.equals(id) || meeting.pupils.containsKey(id));
    }

    static boolean locked(ServerLevel level, BlockPos door) {
        var stage = LEVELS.get(level);
        return stage != null && Humor.active(RULE) && stage.meetings.containsKey(door);
    }

    static void interact(PlayerInteractEvent.RightClickBlock event) {
        if (!(event.getLevel() instanceof ServerLevel level) || !(event.getEntity() instanceof ServerPlayer player)
                || event.getHand() != InteractionHand.MAIN_HAND || !Humor.active(RULE)) return;
        var stage = LEVELS.get(level);
        if (stage == null || stage.meetings.isEmpty()) return;
        var pos = event.getPos();
        var meeting = stage.meetings.get(pos);
        if (meeting == null && level.getBlockState(pos).getBlock() instanceof DoorBlock) meeting = stage.meetings.get(pos.below());
        if (meeting != null) {
            if (meeting.house.contains(player.blockPosition()) && !meeting.pupils.containsKey(player.getUUID())) {
                if (NanningHouse.standable(level, meeting.house.exit())) moveTo(player, meeting.house.exit());
            } else if (eligible(player)) recruit(level, meeting, player);
        } else if (stage.meetings.values().stream().anyMatch(room -> room.house.chest().equals(pos))) {
            player.sendSystemMessage(Component.translatable(LINE + "locked_chest"));
        } else return;
        event.setCancellationResult(InteractionResult.SUCCESS_SERVER);
        event.setCanceled(true);
    }

    private static void recruit(ServerLevel level, Meeting meeting, ServerPlayer player) {
        var house = meeting.house;
        if (!NanningHouse.standable(level, house.entrance()) || !NanningHouse.standable(level, house.exit())) return;
        if (!house.contains(player.blockPosition()) && player.distanceToSqr(Vec3.atBottomCenterOf(house.exit())) <= 9
                && !meeting.seen.contains(player.getUUID()) && !player.hasData(CUSTODY) && meeting.pupils.size() < CAPACITY) {
            meeting.arrivals++;
            admit(level, meeting, player, true);
        }
        if (!meeting.pupils.containsKey(player.getUUID())) return;
        for (var villager : level.getEntitiesOfClass(Villager.class, new AABB(house.exit()).inflate(2), candidate ->
                candidate.isAlive() && candidate.getLeashHolder() == player && !house.contains(candidate.blockPosition()))) {
            if (meeting.pupils.size() >= CAPACITY) break;
            if (meeting.seen.contains(villager.getUUID()) || controlsAi(villager, level)) continue;
            villager.dropLeash();
            villager.getNavigation().stop();
            meeting.arrivals++;
            admit(level, meeting, villager, true);
        }
    }

    private static void moveTo(LivingEntity entity, BlockPos pos) {
        entity.stopRiding();
        var destination = Vec3.atBottomCenterOf(pos);
        if (entity instanceof ServerPlayer player) {
            player.teleportTo(player.level(), destination.x, destination.y, destination.z, Set.of(),
                    player.getYRot(), player.getXRot(), false);
        } else entity.teleportTo(destination.x, destination.y, destination.z);
    }

    private static void returnCustody(ServerPlayer player, boolean useExit) {
        var data = player.getExistingDataOrNull(CUSTODY);
        if (data == null) return;
        var level = player.level();
        var exit = data.exit.pos();
        if (useExit && level.dimension().equals(data.exit.dimension()) && Decoration.loaded(level, exit)) {
            if (!NanningHouse.standable(level, exit)) {
                exit = exit.atY(level.getHeight(Heightmap.Types.MOTION_BLOCKING, exit.getX(), exit.getZ()));
            }
            if (NanningHouse.standable(level, exit)) moveTo(player, exit);
        }
        player.removeData(CUSTODY);
        for (var item : data.items) player.getInventory().placeItemBackInInventory(item, Prediction.SERVER_ONLY);
    }

    static void joined(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) returnCustody(player, true);
    }

    static void respawned(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            removePlayer(player);
            returnCustody(player, false);
        }
    }

    static void changedDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) returnCustody(player, false);
    }

    static void left(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) removePlayer(player);
    }

    private static void removePlayer(ServerPlayer player) {
        var stage = LEVELS.get(player.level());
        if (stage == null) return;
        var id = player.getUUID();
        var invitation = stage.invitations.remove(id);
        if (invitation != null && player.level().getEntity(invitation.guide) instanceof Villager guide) guide.getNavigation().stop();
        stage.meetings.values().forEach(meeting -> meeting.pupils.remove(id));
    }

    private NanningProject() {}
}
