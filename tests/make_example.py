"""Write the invented reader's Goodreads export. The reader isn't real; the books are."""
import csv, os
B = """The Thursday Murder Club|Richard Osman|4|read|Warm and clever. I would live in this village.|369
The Man Who Died Twice|Richard Osman|4|read||422
Gaudy Night|Dorothy L. Sayers|5|read|The mystery is almost beside the point. I loved the work and the talk.|528
Strong Poison|Dorothy L. Sayers|4|read||252
The Five Red Herrings|Dorothy L. Sayers|2|read|Train timetables. I stopped caring who did it.|354
The Daughter of Time|Josephine Tey|5|read|Solved from a hospital bed, by thinking. Perfect.|206
Brat Farrar|Josephine Tey|4|read||275
Magpie Murders|Anthony Horowitz|3|read|Ingenious, but I felt handled.|464
The Sweetness at the Bottom of the Pie|Alan Bradley|4|read||373
The No. 1 Ladies' Detective Agency|Alexander McCall Smith|4|read||235
The Girl with the Dragon Tattoo|Stieg Larsson|2|read|Too cruel. The cruelty was the plot.|465
Gone Girl|Gillian Flynn|2|read|Very smart. Nobody in it I wanted to spend an evening with.|415
In the Woods|Tana French|3|read|Beautiful, and then it left me standing in the woods.|429
All Creatures Great and Small|James Herriot|5|read|Funny, muddy, kind. He is good at his job and it matters.|442
The Remains of the Day|Kazuo Ishiguro|5|read|A man who did his job too well.|258
Klara and the Sun|Kazuo Ishiguro|3|read||303
84, Charing Cross Road|Helene Hanff|5|read|Read it standing up in the shop.|97
Miss Pettigrew Lives for a Day|Winifred Watson|5|read||234
Excellent Women|Barbara Pym|5|read|Nothing happens and I laughed on every page.|256
Quartet in Autumn|Barbara Pym|4|read||218
Cold Comfort Farm|Stella Gibbons|4|read||233
Heartburn|Nora Ephron|4|read||179
Kitchen Confidential|Anthony Bourdain|4|read|The kitchen shifts are the best part.|312
The Soul of a New Machine|Tracy Kidder|5|read|I don't care about computers and I could not put it down.|293
Longitude|Dava Sobel|4|read||184
The Shepherd's Life|James Rebanks|4|read||304
A Month in the Country|J.L. Carr|5|read|He uncovers a wall painting and gets better. That's all. It's everything.|135
Station Eleven|Emily St. John Mandel|3|read||333
Eleanor Oliphant Is Completely Fine|Gail Honeyman|3|read|I could see the lesson coming.|327
A Man Called Ove|Fredrik Backman|3|read|Pushed my buttons, and I noticed the pushing.|337
The Name of the Rose|Umberto Eco|0|dnf||536
A Little Life|Hanya Yanagihara|0|dnf|No. Page 200 was enough.|720
The Goldfinch|Donna Tartt|0|currently-reading||771
Wolf Hall|Hilary Mantel|0|to-read||604
The Dig|John Preston|0|to-read||231
Lolly Willowes|Sylvia Townsend Warner|0|to-read||222
Piranesi (Hardcover)|Susanna Clarke|0|to-read||245""".splitlines()
H = ["Book Id","Title","Author","Author l-f","Additional Authors","ISBN","ISBN13","My Rating","Average Rating","Publisher","Binding","Number of Pages","Year Published","Original Publication Year","Date Read","Date Added","Bookshelves","Bookshelves with positions","Exclusive Shelf","My Review","Spoiler","Private Notes","Read Count","Owned Copies"]
out = os.path.join(os.path.dirname(__file__), "..", "examples", "goodreads_library_export.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, H); w.writeheader()
    for i, line in enumerate(B, 1):
        t, a, r, shelf, review, pages = line.split("|")
        w.writerow({"Book Id": i, "Title": t, "Author": a, "ISBN": '=""', "ISBN13": '=""', "My Rating": r,
                    "Number of Pages": pages, "Date Added": f"2025/{i % 12 + 1:02d}/11", "Bookshelves": "" if shelf == "read" else shelf,
                    "Exclusive Shelf": shelf, "My Review": review, "Private Notes": "private: never import" if i == 1 else ""})
