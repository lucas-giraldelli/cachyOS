function troca-conta --description 'Pick the Claude account (pclaude) and reconnect Remote Control'
    set -l store $HOME/.claude-personal/contas
    set -l current (jq -r '.oauthAccount.emailAddress // empty' $HOME/.claude-personal/.claude.json)
    set -l accounts
    for d in $store/*/
        set -a accounts (basename $d)
    end
    if test (count $accounts) -eq 0
        echo "no accounts saved in $store"
        return 1
    end
    echo "choose account:"
    for i in (seq (count $accounts))
        set -l email $accounts[$i]
        set -l name (jq -r '.displayName // .organizationName // empty' $store/$email/account.json 2>/dev/null)
        set -l mark ""
        test "$email" = "$current"; and set mark " (current)"
        echo "$i - $name · $email$mark"
    end
    read -l -P "> " n
    if not string match -qr '^[0-9]+$' -- $n; or test $n -lt 1 -o $n -gt (count $accounts)
        echo "nothing changed"
        return 1
    end
    claude-conta $accounts[$n]
end
