package dev.beatjap.recruit;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.SimpleCommandExceptionType;
import dev.beatjap.Beatjap;
import dev.beatjap.battle.BattleDemolition;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.SoldierTier;
import dev.beatjap.soldier.SoldierUnit;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Predicate;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.capabilities.EntityCapability;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.EventHooks;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.network.PacketDistributor;
import org.jspecify.annotations.Nullable;

public final class Recruitment {
    private static final SimpleCommandExceptionType INVALID_FACTION = new SimpleCommandExceptionType(text("invalid_faction"));
    private static final TagKey<VillagerProfession> NOT_RECRUITABLE = TagKey.create(Registries.VILLAGER_PROFESSION,
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "not_recruitable"));
    private static final EntityCapability<Runnable, Mob> SELECT =
            EntityCapability.create(Identifier.parse("beatjapgun:select_guard"), Runnable.class, Mob.class);
    private static final EntityCapability<Runnable, Mob> RECALL =
            EntityCapability.create(Identifier.parse("beatjapgun:recall_guard"), Runnable.class, Mob.class);

    private Recruitment() {}

    public static void register(IEventBus bus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, RecruitConfig.SPEC, "beatjap-recruit-server.toml");
        PlayerRecruitData.register(bus);
        bus.addListener(RecruitPackets::register);
        bus.addListener(Recruitment::crewOrders);
        CombatRecord.register();
        NeoForge.EVENT_BUS.addListener(Recruitment::interact);
        NeoForge.EVENT_BUS.addListener(Recruitment::loadSoldier);
        NeoForge.EVENT_BUS.addListener(Recruitment::removeSoldier);
        NeoForge.EVENT_BUS.addListener(Recruitment::preventFriendlyDamage);
        NeoForge.EVENT_BUS.addListener(Recruitment::registerCommands);
    }

    private static void crewOrders(RegisterCapabilitiesEvent event) {
        var order = EntityCapability.create(Identifier.parse("beatjap:crew_post"), Runnable.class, BlockPos.class);
        for (var faction : SoldierFaction.values())
            event.registerEntity(order, faction.soldierType(), FactionSoldier::crewOrder);
    }

    public static int followTeleportDistance() {
        return RecruitConfig.TELEPORT_DISTANCE.get();
    }

    public static MutableComponent text(String key, Object... arguments) {
        return Component.translatable("recruit.beatjap." + key, arguments);
    }

    private static void interact(PlayerInteractEvent.EntityInteract event) {
        var player = event.getEntity();
        if (!player.isShiftKeyDown() || !player.isAlive() || player.isSpectator()) {
            return;
        }
        var target = event.getTarget();
        var hand = event.getHand();
        var held = player.getItemInHand(hand);
        boolean coins = held.is(Items.EMERALD);
        boolean bothHandsEmpty = player.getMainHandItem().isEmpty() && player.getOffhandItem().isEmpty();
        if (target instanceof Villager villager && coins) {
            if (player instanceof ServerPlayer serverPlayer) {
                recruit(serverPlayer, villager, hand);
            }
        } else if (target instanceof FactionSoldier soldier && player.getUUID().equals(soldier.getOwnerId())
                && (coins || hand == InteractionHand.MAIN_HAND && bothHandsEmpty)) {
            if (player instanceof ServerPlayer serverPlayer && soldier.isAlive()) {
                if (coins) {
                    promote(serverPlayer, soldier, held);
                } else if (soldier.level() == serverPlayer.level() && serverPlayer.isWithinEntityInteractionRange(soldier, 0)) {
                    var action = player.getCapability(soldier.toggleGuardPost() ? SELECT : RECALL, soldier);
                    if (action != null) action.run();
                }
            }
        } else {
            return;
        }
        event.setCanceled(true);
        event.setCancellationResult(InteractionResult.SUCCESS);
    }

    private static void recruit(ServerPlayer player, Villager villager, InteractionHand hand) {
        ServerLevel level = player.level();
        var stack = player.getItemInHand(hand);
        int cost = RecruitConfig.RECRUIT_COST.get();
        if (!villager.isAlive() || villager.level() != level || !player.isWithinEntityInteractionRange(villager, 0.0)
                || !stack.is(Items.EMERALD)) {
            message(player, "offer_expired");
            return;
        }
        if (RecruitConfig.REQUIRE_ADULT.get() && villager.isBaby()) {
            message(player, "adult_required");
            return;
        }
        var profession = villager.getVillagerData().profession();
        if (profession.is(NOT_RECRUITABLE)
                || (RecruitConfig.REQUIRE_UNEMPLOYED.get() && !profession.is(VillagerProfession.NONE))
                || RecruitConfig.BLOCKED_PROFESSIONS.get().stream().map(Identifier::parse)
                        .anyMatch(id -> profession.is(id))
                || hasMachineJobSite(level.getServer(), villager)) {
            message(player, "profession_blocked");
            return;
        }
        if (RecruitConfig.REQUIRE_BELL.get() && level.getPoiManager().find(poi -> poi.is(PoiTypes.MEETING), pos -> true,
                villager.blockPosition(), RecruitConfig.BELL_RADIUS.get(), PoiManager.Occupancy.ANY).isEmpty()) {
            message(player, "bell_required", RecruitConfig.BELL_RADIUS.get());
            return;
        }
        if (!canPay(player, stack, cost)) {
            return;
        }

        var faction = PlayerRecruitData.faction(player);
        if (faction == null) {
            offerFaction(player, villager, hand);
            return;
        }
        var account = RecruitData.get(level).account(player.getUUID());
        var rank = RecruitConfig.rank(account.score);
        if (rank == null || !rank.allows(SoldierTier.PRIVATE)) {
            message(player, "rank_required");
            return;
        }
        if (RecruitConfig.ENFORCE_LIMIT.get() && account.size() >= rank.limit().get()) {
            message(player, "troop_limit", rank.limit().get());
            return;
        }
        var unit = SoldierUnit.find(level.registryAccess(), faction, SoldierTier.PRIVATE).orElse(null);
        var soldier = faction.soldierType().create(level, EntitySpawnReason.CONVERSION);
        if (unit == null || soldier == null) {
            message(player, "unit_unavailable");
            return;
        }
        soldier.snapTo(villager.position(), villager.getYRot(), villager.getXRot());
        soldier.setSpawnUnit(unit.key().identifier());
        soldier.setOwner(player.getUUID());
        soldier.setCustomName(villager.getCustomName());
        soldier.setCustomNameVisible(villager.isCustomNameVisible());
        EventHooks.finalizeMobSpawn(soldier, level, level.getCurrentDifficultyAt(soldier.blockPosition()),
                EntitySpawnReason.CONVERSION, null);
        if (!level.addFreshEntity(soldier)) {
            message(player, "unit_unavailable");
            return;
        }
        account.add(soldier.getUUID());
        stack.shrink(cost);
        villager.releasePoi(MemoryModuleType.HOME);
        villager.releasePoi(MemoryModuleType.JOB_SITE);
        villager.releasePoi(MemoryModuleType.POTENTIAL_JOB_SITE);
        villager.releasePoi(MemoryModuleType.MEETING_POINT);
        villager.discard();
        message(player, "recruited", soldier.getDisplayName());
    }

    private static boolean hasMachineJobSite(MinecraftServer server, Villager villager) {
        if (!BuiltInRegistries.BLOCK.getTagOrEmpty(BattleDemolition.TARGETS).iterator().hasNext()) {
            return false;
        }
        var brain = villager.getBrain();
        return isMachineJobSite(server, brain.getMemory(MemoryModuleType.JOB_SITE).orElse(null))
                || isMachineJobSite(server, brain.getMemory(MemoryModuleType.POTENTIAL_JOB_SITE).orElse(null));
    }

    private static boolean isMachineJobSite(MinecraftServer server, @Nullable GlobalPos site) {
        if (site == null) return false;
        var level = server.getLevel(site.dimension());
        return level != null && level.isLoaded(site.pos()) && level.getBlockState(site.pos()).is(BattleDemolition.TARGETS);
    }

    private static void offerFaction(ServerPlayer player, Villager villager, InteractionHand hand) {
        var factions = RecruitConfig.SELECTABLE_FACTIONS.get().stream().distinct().map(SoldierFaction.CODEC::byName).toList();
        if (factions.isEmpty()) {
            message(player, "no_factions");
            return;
        }
        var offer = new Offer(UUID.randomUUID(), villager, hand, player.level().getGameTime() + 1200);
        player.setData(PlayerRecruitData.OFFER, Optional.of(offer));
        PacketDistributor.sendToPlayer(player, new RecruitPackets.ChooseFaction(offer.token(), factions));
    }

    static void chooseFaction(ServerPlayer player, UUID token, SoldierFaction faction) {
        var offer = player.getData(PlayerRecruitData.OFFER).orElse(null);
        if (offer == null || !offer.token().equals(token) || PlayerRecruitData.faction(player) != null
                || !RecruitConfig.SELECTABLE_FACTIONS.get().contains(faction.getSerializedName())) {
            return;
        }
        player.removeData(PlayerRecruitData.OFFER);
        if (!player.isAlive() || player.isSpectator() || player.level() != offer.villager().level()
                || player.level().getGameTime() > offer.expiresAt() || !offer.villager().isAlive()
                || !player.isWithinEntityInteractionRange(offer.villager(), 0.0)) {
            message(player, "offer_expired");
            return;
        }
        PlayerRecruitData.setFaction(player, faction);
        recruit(player, offer.villager(), offer.hand());
    }

    private static void promote(ServerPlayer player, FactionSoldier soldier, ItemStack held) {
        var tier = soldier.getTier();
        if (tier == null || tier == SoldierTier.DIVISION) {
            message(player, tier == null ? "unit_unavailable" : "max_tier");
            return;
        }
        var next = SoldierTier.values()[tier.ordinal() + 1];
        var account = RecruitData.get(player.level()).account(player.getUUID());
        var rank = RecruitConfig.rank(account.score);
        if (rank == null || !rank.allows(next)) {
            message(player, "rank_required");
            return;
        }
        int cost = RecruitConfig.PROMOTION_COST.get();
        if (!canPay(player, held, cost)) {
            return;
        }
        var unit = SoldierUnit.find(player.registryAccess(), soldier.getFaction(), next).orElse(null);
        if (unit == null) {
            message(player, "unit_unavailable");
            return;
        }
        soldier.setSpawnUnit(unit.key().identifier());
        held.shrink(cost);
        message(player, "promoted_soldier", Component.translatable("entity.beatjap." + unit.key().identifier().getPath()));
    }

    private static boolean canPay(ServerPlayer player, ItemStack held, int cost) {
        if (held.getCount() < cost) {
            message(player, "need_emeralds", cost);
            return false;
        }
        return true;
    }

    private static void message(ServerPlayer player, String key, Object... arguments) {
        player.sendSystemMessage(text(key, arguments));
    }

    private static void loadSoldier(EntityJoinLevelEvent event) {
        if (event.loadedFromDisk() && event.getLevel() instanceof ServerLevel level
                && event.getEntity() instanceof FactionSoldier soldier && soldier.isAlive() && soldier.getOwnerId() != null) {
            RecruitData.get(level).account(soldier.getOwnerId()).add(soldier.getUUID());
        }
    }

    private static void removeSoldier(EntityLeaveLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel level && event.getEntity() instanceof FactionSoldier soldier
                && soldier.getOwnerId() != null && soldier.getRemovalReason() != null && soldier.getRemovalReason().shouldDestroy()) {
            var account = RecruitData.get(level).find(soldier.getOwnerId());
            if (account != null) {
                account.remove(soldier.getUUID());
            }
        }
    }

    private static void preventFriendlyDamage(LivingIncomingDamageEvent event) {
        if (event.getSource().getEntity() instanceof FactionSoldier soldier && soldier.getOwnerId() != null
                && soldier.isAlliedTo(event.getEntity())) {
            event.setCanceled(true);
        }
    }

    private static void registerCommands(RegisterCommandsEvent event) {
        Predicate<CommandSourceStack> op = Commands.hasPermission(Commands.LEVEL_GAMEMASTERS);
        event.getDispatcher().register(Commands.literal("beatjap")
                .then(Commands.literal("record")
                        .executes(context -> showRecord(context.getSource(), context.getSource().getPlayerOrException()))
                        .then(Commands.argument("player", EntityArgument.player()).requires(op)
                                .executes(context -> showRecord(context.getSource(), EntityArgument.getPlayer(context, "player")))
                                .then(Commands.literal("set").then(Commands.argument("score", IntegerArgumentType.integer(0))
                                        .executes(context -> {
                                            ServerPlayer player = EntityArgument.getPlayer(context, "player");
                                            CombatRecord.set(player, IntegerArgumentType.getInteger(context, "score"));
                                            return showRecord(context.getSource(), player);
                                        })))))
                .then(Commands.literal("side").requires(op)
                        .then(Commands.argument("player", EntityArgument.player()).then(Commands.literal("set")
                                .then(Commands.argument("faction", StringArgumentType.word())
                                        .suggests((context, builder) -> SharedSuggestionProvider.suggest(
                                                List.of(SoldierFaction.values()).stream().map(SoldierFaction::getSerializedName), builder))
                                        .executes(context -> setSide(context.getSource(), EntityArgument.getPlayer(context, "player"),
                                                StringArgumentType.getString(context, "faction"))))))));
    }

    private static int showRecord(CommandSourceStack source, ServerPlayer player) {
        var summary = CombatRecord.summary(player);
        source.sendSuccess(() -> text("player_summary", player.getDisplayName(), summary.message()), false);
        return 1;
    }

    private static int setSide(CommandSourceStack source, ServerPlayer player, String name) throws CommandSyntaxException {
        SoldierFaction faction = SoldierFaction.CODEC.byName(name);
        if (faction == null) {
            throw INVALID_FACTION.create();
        }
        PlayerRecruitData.setFaction(player, faction);
        source.sendSuccess(() -> text("side_set", player.getDisplayName(), text("faction." + name)), false);
        return 1;
    }

    record Offer(UUID token, Villager villager, InteractionHand hand, long expiresAt) {}
}
