package dev.beatjap.battle;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.world.BossEvent;
import org.jspecify.annotations.Nullable;

public final class Battle {
    private static final int MAX_WAVE_SIZE = 8;
    static final Codec<Battle> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            UUIDUtil.CODEC.fieldOf("id").forGetter(Battle::id),
            BlockPos.CODEC.fieldOf("target").forGetter(Battle::target),
            BattleNames.Place.CODEC.fieldOf("place").forGetter(battle -> battle.place),
            Codec.STRING.fieldOf("suffix").forGetter(battle -> battle.suffix),
            Codec.intRange(1, Integer.MAX_VALUE).fieldOf("occurrence").forGetter(battle -> battle.occurrence),
            Codec.intRange(1, BattleConfig.MAX_FORCE).fieldOf("size").forGetter(battle -> battle.size),
            Codec.LONG.fieldOf("deadline").forGetter(battle -> battle.deadline),
            Codec.LONG.fieldOf("next_wave").forGetter(battle -> battle.nextWave),
            Codec.INT.fieldOf("deployed").forGetter(battle -> battle.deployed),
            Codec.INT.fieldOf("directions").forGetter(battle -> battle.directions),
            UUIDUtil.CODEC.listOf().fieldOf("members").forGetter(battle -> List.copyOf(battle.members)),
            Codec.BOOL.optionalFieldOf("random_attack", false).forGetter(battle -> battle.randomAttack),
            BattlePost.CODEC.listOf(0, BattleConfig.MAX_FORCE).optionalFieldOf("posts", List.of()).forGetter(Battle::posts)
    ).apply(instance, Battle::new));

    private final UUID id;
    private final BlockPos target;
    private final BattleNames.Place place;
    private final String suffix;
    private final int occurrence;
    final int size;
    final long deadline;
    private final Component name;
    final ServerBossEvent bar;
    final Set<UUID> members;
    final boolean randomAttack;
    private final List<BattlePost> posts;
    long nextWave;
    int deployed;
    int directions;

    Battle(UUID id, BlockPos target, BattleNames.Place place, String suffix, int occurrence, int size, long deadline,
            long nextWave, boolean randomAttack) {
        this(id, target, place, suffix, occurrence, size, deadline, nextWave, 0, 0, List.of(), randomAttack, List.of());
        if (randomAttack) posts.addAll(BattlePost.plan(id, suffix, size, nextWaveSize()));
    }

    private Battle(UUID id, BlockPos target, BattleNames.Place place, String suffix, int occurrence, int size, long deadline,
            long nextWave, int deployed, int directions, List<UUID> members, boolean randomAttack, List<BattlePost> posts) {
        this.id = id;
        this.target = target.immutable();
        this.place = place;
        this.suffix = suffix;
        this.occurrence = occurrence;
        this.size = size;
        this.deadline = deadline;
        this.nextWave = nextWave;
        this.deployed = deployed;
        this.directions = directions;
        this.members = new LinkedHashSet<>(members);
        this.randomAttack = randomAttack;
        this.posts = new ArrayList<>(posts);
        name = BattleNames.title(place, suffix, occurrence);
        bar = new ServerBossEvent(id, name, BossEvent.BossBarColor.RED, BossEvent.BossBarOverlay.PROGRESS);
    }

    public UUID id() {
        return id;
    }

    public BlockPos target() {
        return target;
    }

    public Component name() {
        return name;
    }

    public List<BattlePost> posts() {
        return List.copyOf(posts);
    }

    public @Nullable BattlePost postFor(UUID member) {
        for (var post : posts) {
            if (member.equals(post.member().orElse(null))) return post;
        }
        return null;
    }

    void deploy(UUID member) {
        members.add(member);
        deployed++;
        for (int i = 0; i < posts.size(); i++) {
            var post = posts.get(i);
            if (post.ordinal() == deployed) {
                posts.set(i, new BattlePost(deployed, post.kind(), Optional.of(member)));
                break;
            }
        }
    }

    int nextWaveSize() {
        int waveCount = Math.max(2, Math.ceilDiv(size, MAX_WAVE_SIZE));
        return Math.min(size - deployed, Math.ceilDiv(size, waveCount));
    }

    int remaining() {
        return size - deployed + members.size();
    }
}
